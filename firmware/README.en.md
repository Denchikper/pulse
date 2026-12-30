# Pulse firmware for WT32-ETH01

[Русский](README.md)

The profile targets an ESP32 with 4 MiB of SPI flash (DIO, 40 MHz). The partition table includes NVS, OTA metadata, and two 1920 KiB application slots. The bootloader starts `ota_0` when the OTA metadata is empty.

The bootloader supports application rollback. When OTA is implemented, a new version must confirm successful startup after its self-check.

## Build

In an ESP-IDF v5.4.3 environment, run from `firmware/`:

```sh
idf.py build
```

## Verify on hardware

Connect the test board over UART and put it into download mode. Set the serial port and check the flash size before writing:

```sh
python -m esptool --chip esp32 --port "$PORT" flash_id
```

This layout requires at least 4 MiB. If the board previously used a different layout, use a clean test board or back up any data you need before erasing the flash. Flash the firmware, return the board to normal boot mode, and check the log:

```sh
idf.py -p "$PORT" flash monitor
```

A 4 MiB board should log `WT32-ETH01 flash: 4194304 bytes` and `Pulse firmware started`.
