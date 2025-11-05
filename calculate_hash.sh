#!/bin/bash
# calculate_hash.sh
DEVICE=$1
if [ -z "$DEVICE" ]; then echo "ERROR: No device specified."; exit 1; fi
# Calculate SHA256 hash of the first 100MB of the drive for a representative fingerprint.
dd if="$DEVICE" bs=1M count=100 2>/dev/null | sha256sum | awk '{print $1}'