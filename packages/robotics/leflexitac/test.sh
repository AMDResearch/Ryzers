#!/bin/bash

# Copyright (C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT

# Offline smoke test: ROCm torch, GPU access, LeRobot and tactile modules.
echo "Running tests for leflexitac..."
python /ryzers/test_leflexitac.py
if [ $? -eq 0 ]; then
  echo "Tests passed!"
else
  echo "Tests failed!"
  exit 1
fi
