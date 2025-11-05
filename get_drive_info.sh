#!/bin/bash
# get_drive_info.sh
DEVICE=$1
if ! command -v smartctl &> /dev/null; then echo '{"error": "smartctl not found"}'; exit 1; fi
if [ -z "$DEVICE" ]; then echo '{"error": "No device specified"}'; exit 1; fi
smartctl -a -j "$DEVICE"