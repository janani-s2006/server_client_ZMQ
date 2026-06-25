import argparse
import csv
import math
import struct
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List
import zmq 


MAGIC_WORD = bytes([0x02, 0x01, 0x04, 0x03, 0x06, 0x05, 0x08, 0x07])
HEADER_LENGTH = 40
MAX_PACKET_SIZE = 65536


@dataclass
class DetectedObject:
    x: float
    y: float
    z: float
    velocity: float
    range_m: float


def find_complete_packets(buffer: bytearray) -> List[bytes]:
    packets = []

    while True:
        idx = buffer.find(MAGIC_WORD)
        if idx == -1:
            if len(buffer) > len(MAGIC_WORD) * 2:
                del buffer[: len(MAGIC_WORD) * 2]
            break

        if idx > 0:
            del buffer[:idx]

        if len(buffer) < HEADER_LENGTH:
            break

        total_packet_len = struct.unpack_from("<I", buffer, 12)[0]
        if total_packet_len <= 0 or total_packet_len > MAX_PACKET_SIZE:
            del buffer[: len(MAGIC_WORD)]
            continue

        if len(buffer) < total_packet_len:
            break

        packet = bytes(buffer[:total_packet_len])
        packets.append(packet)
        del buffer[:total_packet_len]

    return packets


def parse_detected_objects(packet: bytes) -> List[DetectedObject]:
    objects: List[DetectedObject] = []
    if len(packet) < HEADER_LENGTH:
        return objects

    offset = HEADER_LENGTH
    while offset + 8 <= len(packet):
        try:
            tlv_type, tlv_length = struct.unpack_from("<II", packet, offset)
        except struct.error:
            break

        offset += 8
        if tlv_length == 0:
            continue

        if offset + tlv_length > len(packet):
            break

        tlv_data = packet[offset: offset + tlv_length]
        if tlv_type == 1:
            obj_size = 16
            for i in range(0, len(tlv_data), obj_size):
                if i + obj_size > len(tlv_data):
                    break
                try:
                    x, y, z, velocity = struct.unpack_from("<ffff", tlv_data, i)
                except struct.error:
                    break
                range_m = math.sqrt(x * x + y * y + z * z)
                objects.append(DetectedObject(x, y, z, velocity, range_m))

        offset += tlv_length

    return objects


class RadarClient:
    def __init__(self, host: str, port: int, csv_path: Path | None = None, verbose: bool = False):
        self.host = host
        self.port = port
        self.csv_path = csv_path
        self.verbose = verbose
        
        # ZMQ Engine initialization
        self.context = zmq.Context()
        self.subscriber = None
        
        self.buffer = bytearray()
        self.packet_count = 0
        self.object_count = 0
        self.csv_writer = None
        self.csv_file = None

    def connect(self) -> None:
        # Create a SUB (Subscriber) socket pattern
        self.subscriber = self.context.socket(zmq.SUB)
        connection_str = f"tcp://{self.host}:{self.port}"
        self.subscriber.connect(connection_str)
        
        # ZMQ SUB requires you to subscribe explicitly. 
        # Passing an empty string (b"") catches all incoming topics/streams.
        self.subscriber.setsockopt(zmq.SUBSCRIBE, b"")
        print(f"Connected to ZMQ radar server fabric at {connection_str}")

        if self.csv_path:
            self.csv_file = open(self.csv_path, "a", newline="", encoding="utf-8")
            self.csv_writer = csv.writer(self.csv_file)
            if self.csv_file.tell() == 0:
                self.csv_writer.writerow(["timestamp", "x", "y", "z", "velocity", "range_m"])

    def run(self) -> None:
        if self.subscriber is None:
            self.connect()

        try:
            while True:
                # ZMQ handles low-level message delimiting smoothly
                data = self.subscriber.recv()
                if not data:
                    continue

                self.buffer.extend(data)
                packets = find_complete_packets(self.buffer)
                for packet in packets:
                    self.packet_count += 1
                    objects = parse_detected_objects(packet)
                    self.object_count += len(objects)
                    self._report(packet, objects)

        except KeyboardInterrupt:
            print("Interrupted by user")
        except Exception as exc:
            print(f"Client error: {exc}")
        finally:
            self.close()

    def _report(self, packet: bytes, objects: List[DetectedObject]) -> None:
        summary = f"Packet {self.packet_count}: {len(packet)} bytes, {len(objects)} objects"
        if self.verbose:
            print(summary)
        elif self.packet_count % 10 == 0:
            print(summary + f" (total objects: {self.object_count})")

        for obj in objects:
            line = f"   x={obj.x:.3f} y={obj.y:.3f} z={obj.z:.3f} v={obj.velocity:.3f} r={obj.range_m:.3f}"
            if self.verbose:
                print(line)
            if self.csv_writer:
                self.csv_writer.writerow([time.time(), obj.x, obj.y, obj.z, obj.velocity, obj.range_m])
        if self.csv_file:
            self.csv_file.flush()

    def close(self) -> None:
        if self.csv_file is not None:
            self.csv_file.close()
            self.csv_file = None

        if self.subscriber is not None:
            try:
                self.subscriber.close()
                self.context.term()
            except Exception:
                pass
            self.subscriber = None

        print(f"Stopped client. Packets received: {self.packet_count}, objects parsed: {self.object_count}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Radar ZMQ client for parsing AWR1843 raw data")
    parser.add_argument("--host", default="10.11.4.32", help="Radar server host")
    parser.add_argument("--port", default=5000, type=int, help="Radar server port")
    parser.add_argument("--csv", default="radar_capture.csv", help="CSV output path") 
    parser.add_argument("--verbose", action="store_true", help="Print every object in detail")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    csv_path = Path(args.csv) if args.csv else None
    client = RadarClient(host=args.host, port=args.port, csv_path=csv_path, verbose=args.verbose)
    client.run()


if __name__ == "__main__":
    main()