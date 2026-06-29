# Radar ZMQ Server-Client System

A distributed radar data acquisition and processing system for Texas Instruments (TI) IWR/AWR series millimeter-wave sensors. This project provides real-time radar data streaming over network using ZeroMQ (ZMQ) messaging protocol.

## Overview

This system consists of two main components:

- **Server** (`server.py`): Runs on the machine connected to the radar hardware. Configures the radar and streams raw sensor data over ZMQ.
- **Client** (`client.py`): Connects to the server over the network, receives radar data, parses detected objects, and optionally saves results to CSV.

### Key Features

- **Real-time Data Streaming**: Uses ZeroMQ for efficient, scalable network communication
- **Hardware Configuration**: Automatically uploads TI radar configuration from `.cfg` files via serial port
- **Object Detection**: Parses raw binary radar packets and extracts detected object information (position, velocity, range)
- **Data Logging**: Optional CSV export of all detected objects with timestamps
- **Verbose Reporting**: Real-time console output with packet statistics
- **Network-Ready**: Server binds to all interfaces (0.0.0.0) allowing remote clients to connect

## System Requirements

### Hardware
- **Radar Sensor**: TI IWR1843/AWR1843 or compatible mmWave sensor
- **Host Computer**: Windows, Linux, or macOS with USB/serial connectivity
- **Network**: For distributed setup, both server and client need network connectivity

### Software
- Python 3.8 or higher
- See `requirements.txt` for Python dependencies

## Installation

### 1. Clone or Download the Project

```bash
cd server_client
```

### 2. Install Dependencies

Create and activate a Python virtual environment (recommended):

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

Install required packages:
```bash
pip install -r requirements.txt
```

## Configuration

### Radar Configuration File (`profile.cfg`)

The `profile.cfg` file contains radar-specific settings including:
- Sensor parameters (channel config, ADC settings)
- Detection parameters (profiling, chirp, frame configuration)
- CFAR parameters (detection thresholds)
- Tracker parameters (object tracking settings)
- Antenna geometry and phase rotation

**Note**: This file is specific to your radar model and use case. Refer to the TI mmWave SDK documentation for detailed parameter explanations.

### Serial Port Configuration

Identify your radar's serial ports:
- **Configuration/User UART**: Used to upload `.cfg` file and send commands (typically COM3 on Windows)
- **Data/MSS UART**: Streams raw binary radar data (typically COM4 on Windows)

**Windows**: Check Device Manager → Ports (COM & LPT)
**Linux**: Run `ls /dev/ttyUSB*` or `ls /dev/ttyACM*`
**macOS**: Run `ls /dev/tty.usbserial*`

## Usage

### Server

Start the server with default settings:

```bash
python server.py
```

### Server with Custom Configuration

```bash
python server.py \
  --cfg_port COM3 \
  --data_port COM4 \
  --cfg_file profile.cfg \
  --port 5000
```

**Arguments:**
- `--cfg_port`: Configuration/User UART port (default: COM3)
- `--data_port`: Data/MSS UART port (default: COM4)
- `--cfg_file`: Path to radar configuration file (default: profile.cfg)
- `--port`: Network port for ZMQ Publisher (default: 5000)

**Expected Output:**
```
Opening Configuration Port: COM3 at 115200 baud...
 Sent Config Line: sensorStop
 Sent Config Line: flushCfg
 Sent Config Line: dfeDataOutputMode 1
 ...
 Radar configuration completed successfully.

ZMQ Publisher bound to tcp://0.0.0.0:5000
Opening Data Port: COM4 at 921600 baud...
Streaming data... Press Ctrl+C to stop.
```

### Client

In a separate terminal (can be on the same machine or a different computer):

```bash
python client.py
```

### Client with Custom Configuration

```bash
python client.py \
  --host 10.11.4.32 \
  --port 5000 \
  --csv radar_capture.csv \
  --verbose
```

**Arguments:**
- `--host`: Server hostname or IP address (default: 10.11.4.32)
- `--port`: ZMQ Publisher port on server (default: 5000)
- `--csv`: CSV output file path (default: radar_capture.csv)
- `--verbose`: Print every detected object in detail (default: False, shows summary every 10 packets)

**Expected Output:**
```
Connected to ZMQ radar server fabric at tcp://10.11.4.32:5000
Packet 1: 256 bytes, 3 objects
   x=2.543 y=8.123 z=0.234 v=0.012 r=8.532
   x=3.102 y=9.456 z=0.156 v=-0.045 r=9.823
   x=1.876 y=7.234 z=0.089 v=0.023 r=7.654
...
Packet 10: 256 bytes, 3 objects (total objects: 32)
```

## Output Format

### CSV File Format

When running the client with `--csv` option, data is saved in the following format:

| Column | Description | Unit |
|--------|-------------|------|
| timestamp | Unix timestamp when object was detected | seconds |
| x | X-axis position relative to sensor | meters |
| y | Y-axis position relative to sensor | meters |
| z | Z-axis position (elevation) | meters |
| velocity | Radial velocity of object | m/s |
| range_m | Distance from sensor to object | meters |

**Example CSV Output:**
```
timestamp,x,y,z,velocity,range_m
1688169234.567,2.543,8.123,0.234,0.012,8.532
1688169234.568,3.102,9.456,0.156,-0.045,9.823
1688169234.569,1.876,7.234,0.089,0.023,7.654
```

## Common Issues and Troubleshooting

### Issue: "Serial port not found"
- **Solution**: Check Device Manager for correct COM port numbers
- Verify USB cable is properly connected
- Try different USB ports on your computer
- On Linux/Mac, ensure user has permissions: `sudo usermod -a -G dialout $USER`

### Issue: "Failed to open config port"
- **Solution**: 
  - Ensure `cfg_port` is not in use by another application
  - Try unplugging and reconnecting the USB cable
  - Verify baud rate: Configuration UART should be 115200

### Issue: "Connection refused" or "ZMQ cannot connect"
- **Solution**:
  - Verify server is running: `python server.py`
  - Check firewall settings allow port 5000 (or configured port)
  - For remote connections, use correct server IP address
  - Verify both machines are on same network

### Issue: "No data received" or client shows 0 packets
- **Solution**:
  - Verify radar is powered on and properly connected
  - Check that `--data_port` is correct
  - Confirm serial connection at 921600 baud
  - Try verbose mode to see detailed error messages

### Issue: Incorrect detections or missing objects
- **Solution**:
  - Review `profile.cfg` parameters for your environment
  - Adjust CFAR thresholds in profile.cfg
  - Check antenna orientation and placement
  - Refer to TI mmWave Toolkit and tuning guides

## Network Setup

### Same Machine (Local Testing)

1. Terminal 1: Start server
   ```bash
   python server.py --host localhost
   ```

2. Terminal 2: Start client
   ```bash
   python client.py --host localhost
   ```

### Different Machines (Distributed Setup)

1. On **Server Machine** (connected to radar hardware):
   ```bash
   python server.py
   ```
   Note the machine's IP address (e.g., 192.168.1.100)

2. On **Client Machine** (or multiple clients):
   ```bash
   python client.py --host 192.168.1.100
   ```

### Firewall Configuration

If clients cannot connect, allow the ZMQ port through firewall:

**Windows:**
```powershell
netsh advfirewall firewall add rule name="ZMQ Radar" dir=in action=allow protocol=tcp localport=5000
```

**Linux:**
```bash
sudo ufw allow 5000/tcp
```

## Project Structure

```
server_client/
├── server.py           # Radar server application
├── client.py           # Radar client application
├── profile.cfg         # Radar configuration file
├── radar_capture.csv   # Sample output (auto-generated)
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Performance Notes

- **Data Rate**: Typical radar data rate: 2-10 MB/s (depends on configuration)
- **Packet Size**: Maximum packet size is 65536 bytes
- **Latency**: Network latency typically < 1 ms on local network
- **CPU Usage**: Minimal (~5-10%) for both server and client on modern hardware
- **Storage**: ~30-50 MB per minute for CSV logging (depends on object density)

## Advanced Usage

### Recording and Playback

Record multiple files sequentially:
```bash
for i in {1..10}; do
  python client.py --csv capture_$i.csv
  sleep 60  # Record for 60 seconds
done
```

### Multi-Client Setup

Multiple clients can connect to the same server simultaneously:
```bash
# Terminal 1
python server.py

# Terminal 2
python client.py --csv client1.csv

# Terminal 3
python client.py --csv client2.csv --verbose
```

### Remote Monitoring

Monitor server activity from remote machine:
```bash
python client.py --host <server_ip> --port 5000 --verbose
```

## Dependencies

- **pyzmq**: ZeroMQ Python bindings for network messaging
- **pyserial**: Python serial port interface for radar communication
- **Python standard library**: argparse, csv, dataclasses, math, struct, time, pathlib

See `requirements.txt` for specific versions.

## References

- [TI mmWave SDK Documentation](https://www.ti.com/tool/MMWAVE_SDK)
- [TI IWR1843 Datasheet](https://www.ti.com/product/IWR1843)
- [ZeroMQ Guide](https://zguide.zeromq.org/)
- [Python Serial Documentation](https://pyserial.readthedocs.io/)

## License

Specify your project license here (e.g., MIT, Apache 2.0, GPL, etc.)

## Contributing

Contributions are welcome! Please feel free to:
- Report bugs and issues
- Submit feature requests
- Create pull requests with improvements

## Support

For issues, questions, or suggestions:
- Check the troubleshooting section above
- Review the TI mmWave SDK documentation
- Consult the ZeroMQ guide for network issues
