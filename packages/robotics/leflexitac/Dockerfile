# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT

ARG BASE_IMAGE
FROM ${BASE_IMAGE}

# LeFlexiTac: LeRobot fork with FlexiTac tactile sensing
ARG LEFLEXITAC_REPO=https://github.com/TNA001-AI/lerobot_tactile.git
ARG LEFLEXITAC_COMMIT=6e59779ac4a711155474477e7ab6997d7160ead0

ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /ryzers

RUN apt-get update && apt-get install -y --no-install-recommends \
    git cmake build-essential python3-dev pkg-config \
    libavformat-dev libavcodec-dev libavdevice-dev libavutil-dev \
    libswscale-dev libswresample-dev libavfilter-dev ffmpeg \
    libgl1 libglib2.0-0 speech-dispatcher \
    libxkbcommon-x11-0 libsm6 libice6 mesa-vulkan-drivers fonts-dejavu-core \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# Relax the torch/torchvision/torchcodec upper bounds so pip keeps the ROCm
# torch from the base image instead of pulling CUDA wheels from PyPI.
RUN git clone "${LEFLEXITAC_REPO}" lerobot_tactile && \
    cd lerobot_tactile && \
    git checkout "${LEFLEXITAC_COMMIT}" && \
    sed -i \
        -e 's/"torch>=2.2.1,<2.11.0"/"torch>=2.2.1,<2.13.0"/' \
        -e 's/"torchvision>=0.21.0,<0.26.0"/"torchvision>=0.21.0,<0.28.0"/' \
        -e 's/"torchcodec>=0.2.1,<0.11.0;/"torchcodec>=0.2.1,<0.13.0;/' \
        pyproject.toml && \
    grep -q '"torch>=2.2.1,<2.13.0"' pyproject.toml && \
    grep -q '"torchvision>=0.21.0,<0.28.0"' pyproject.toml && \
    grep -q '"torchcodec>=0.2.1,<0.13.0;' pyproject.toml && \
    pip install --no-cache-dir -e ".[feetech,smolvla]" "transformers==5.3.0"

# The tactile map is recorded already normalized to 0-1, but the dataset viewer
# divides it by 30 again and shows an almost blank map. Display only.
RUN f=src/lerobot/scripts/lerobot_dataset_viz_tactile.py && cd lerobot_tactile && \
    sed -i 's/^TACTILE_NOISE_SCALE = 30.0$/TACTILE_NOISE_SCALE = 1.0/' $f && \
    grep -q '^TACTILE_NOISE_SCALE = 1.0$' $f

# Tk backend for matplotlib, used by the flexitac-heatmap live preview.
RUN apt-get update && apt-get install -y --no-install-recommends python3-tk \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# OpenCV's bundled Qt (tactile heatmap window) looks for fonts in its own empty
# directory and prints a warning per window; point it at the system DejaVu fonts.
RUN ln -s /usr/share/fonts/truetype/dejavu "$(python -c 'import cv2, os; print(os.path.dirname(cv2.__file__))')/qt/fonts"

COPY test.sh /ryzers/test_leflexitac.sh
COPY test_leflexitac.py /ryzers/test_leflexitac.py
COPY entrypoint.sh /ryzers/entrypoint.sh
RUN chmod +x /ryzers/test_leflexitac.sh /ryzers/entrypoint.sh

WORKDIR /ryzers/lerobot_tactile

ENTRYPOINT ["/ryzers/entrypoint.sh"]
CMD /ryzers/test_leflexitac.sh
