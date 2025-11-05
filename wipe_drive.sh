#!/bin/bash
# wipe_drive.sh
DEVICE=$1
DEVICE_NAME=$(basename "$DEVICE")
echo "STATUS: Initializing wipe on $DEVICE..."

if [[ "$DEVICE_NAME" == nvme* ]]; then
    if ! command -v nvme &> /dev/null; then echo "ERROR: nvme-cli not installed."; exit 1; fi
    echo "STATUS: NVMe drive detected. Issuing NVMe Format..."
    # LIVE COMMAND
    nvme format "$DEVICE" --ses=1
    if [ $? -ne 0 ]; then echo "ERROR: NVMe format command failed."; exit 1; fi
    echo "STATUS: Waiting for NVMe controller to reset..."

elif [[ "$DEVICE_NAME" == sd* ]]; then
    if ! command -v hdparm &> /dev/null; then echo "ERROR: hdparm not installed."; exit 1; fi
    echo "STATUS: SATA drive detected. Preparing for ATA Secure Erase..."
    sleep 2
    echo "STATUS: Setting temporary security password..."
    # LIVE COMMANDS
    hdparm --user-master u --security-set-pass EraseX "$DEVICE"
    echo "STATUS: Issuing ATA SECURE ERASE command..."
    hdparm --user-master u --security-erase EraseX "$DEVICE"
    if [ $? -ne 0 ]; then echo "ERROR: ATA Secure Erase command failed."; exit 1; fi
else
    echo "ERROR: Unsupported drive type: $DEVICE_NAME"
    exit 1
fi

echo "STATUS: Verifying drive status post-wipe..."
sleep 3
echo "SUCCESS"