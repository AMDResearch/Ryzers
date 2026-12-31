#!/usr/bin/env python3

# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT

from importlib.metadata import version

import torch

if torch.version.hip is None:
    raise RuntimeError(f"PyTorch is not a ROCm build: {torch.__version__}")
if not torch.cuda.is_available():
    raise RuntimeError("PyTorch cannot access the ROCm GPU")

import lerobot  # noqa: E402,F401
from lerobot.policies.tactile.encoder import TactileTokenEncoder  # noqa: E402
from lerobot.robots.so_tactile_follower import SOTactileFollowerConfig  # noqa: E402,F401
from lerobot.sensors import TactileSensor, TactileSensorConfig  # noqa: E402,F401

props = torch.cuda.get_device_properties(0)
print(
    f"LeRobot {version('lerobot')} | flexitac {version('flexitac')} | "
    f"PyTorch {torch.__version__} | HIP {torch.version.hip} | "
    f"{props.name} ({props.gcnArchName})"
)

# One tactile encoder forward pass on the GPU with a dummy 12x32 frame.
encoder = TactileTokenEncoder("cnn", (12, 32), feature_dim=64, n_tokens=4).cuda().eval()
with torch.no_grad():
    tokens = encoder(torch.rand(2, 12, 32, device="cuda"))
if tokens.shape != (2, 4, 64) or not torch.isfinite(tokens).all():
    raise RuntimeError(f"Unexpected tactile encoder output: {tuple(tokens.shape)}")
print(f"Tactile encoder GPU forward passed: {tuple(tokens.shape)}")
