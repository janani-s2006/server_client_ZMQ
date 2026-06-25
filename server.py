import argparse
import time
from pathlib import Path
import serial
import zmq


class RadarZmqServer:
    def __init__(self, cfg_port: str, data_port: str, cfg_path: Path, port: int):
        self.cfg_port = cfg_port
        self.data_port = data_port
        self.cfg_path = cfg_path
        self.port = port
        
        # Initialize ZeroMQ Publisher Fabric
        self.context = zmq.Context()
        self.publisher = self.context.socket(zmq.PUB)
        
        self.running = True

    def configure_radar(self) -> bool:
        """Reads the .cfg file and uploads it to the radar's configuration port."""
        if not self.cfg_path.exists():
            print(f"Error: Configuration file not found at {self.cfg_path}")
            return False

        print(f"Opening Configuration Port: {self.cfg_port} at 115200 baud...")
        try:
            with serial.Serial(self.cfg_port, 115200, timeout=1) as ser:
                with open(self.cfg_path, "r", encoding="utf-8") as f:
                    for line in f:
                        clean_line = line.strip()
                        # Skip comments and empty lines
                        if not clean_line or clean_line.startswith("%"):
                            continue
                        
                        ser.write((clean_line + "\n").encode("utf-8"))
                        time.sleep(0.05)  # Short delay required by TI bootloader
                        print(f" Sent Config Line: {clean_line}")
                
                print(" Radar configuration completed successfully.\n")
                return True
        except serial.SerialException as exc:
            print(f"Failed to open config port: {exc}")
            return False

    def run(self) -> None:
        """Binds the ZMQ publisher port and streams raw binary from the data port."""
        # Bind to 0.0.0.0 so external client laptops on the network can connect
        bind_address = f"tcp://0.0.0.0:{self.port}"
        self.publisher.bind(bind_address)
        print(f"ZMQ Publisher bound to {bind_address}")

        print(f"Opening Data Port: {self.data_port} at 921600 baud...")
        try:
            with serial.Serial(self.data_port, 921600, timeout=1) as ser:
                print("Streaming data... Press Ctrl+C to stop.")
                
                # Clear any junk bytes currently sitting in the serial buffer cache
                ser.reset_input_buffer()

                while self.running:
                    if ser.in_waiting > 0:
                        # Read all currently available chunks off the serial buffer
                        raw_data = ser.read(ser.in_waiting)
                        
                        # ZMQ pushes this out to all subscribed client laptops instantly
                        self.publisher.send(raw_data)
                        
        except KeyboardInterrupt:
            print("\nShutting down server...")
        except serial.SerialException as exc:
            print(f"Serial port connection error: {exc}")
        finally:
            self.close()

    def close(self) -> None:
        self.running = False
        
        # Optional: Attempt to send stop command to radar if you want it to drop tracking
        try:
            with serial.Serial(self.cfg_port, 115200, timeout=1) as ser:
                ser.write("sensorStop\n".encode("utf-8"))
                print("Sent sensorStop command to radar.")
        except Exception:
            pass

        # Close ZMQ Context gracefully
        if self.publisher is not None:
            self.publisher.close()
            self.context.term()
        print("Server shutdown complete.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Radar ZMQ Server for TI IWR1843")
    parser.add_argument("--cfg_port", default="COM3", help="Application/User UART COM port name")
    parser.add_argument("--data_port", default="COM4", help="Data/MSS UART COM port name")
    parser.add_argument("--cfg_file", default="profile.cfg", help="Path to your radar .cfg file")
    parser.add_argument("--port", default=5000, type=int, help="Network port to host ZMQ Publisher")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    
    server = RadarZmqServer(
        cfg_port=args.cfg_port,
        data_port=args.data_port,
        cfg_path=Path(args.cfg_file),
        port=args.port
    )
    
    # 1. Config the chip first
    if server.configure_radar():
        # 2. Begin listening and publishing streaming loop
        server.run()


if __name__ == "__main__":
    main()