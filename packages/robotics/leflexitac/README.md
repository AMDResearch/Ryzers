# LeFlexiTac

Contains everything you need to build & run a ROCm-enabled [LeFlexiTac](https://github.com/TNA001-AI/lerobot_tactile) container. LeFlexiTac is a LeRobot (0.5.1) fork with [FlexiTac](https://github.com/WT-MM/PyFlexiTac) tactile sensing for imitation learning.

## Build & Run the Docker Container

Running the image verifies the ROCm PyTorch install, the LeFlexiTac imports and a GPU forward pass of the tactile encoder. The image takes about 80 GB of disk space.

```bash
ryzers build leflexitac
ryzers run
```

## Training and Controlling Robot Arms

For this example we use the LeRobot [SO-101](https://huggingface.co/docs/lerobot/en/so101) leader and follower arms, one USB webcam and one FlexiTac sensor mounted on the follower gripper.

### 1. Reference & Config

- **Guide:** Hugging Face “Imitation Learning on Real-World Robots”  
<https://huggingface.co/docs/lerobot/en/il_robots>  
- **LeFlexiTac:** <https://github.com/TNA001-AI/lerobot_tactile>  
- **`config.yaml`:**  
  - Calibration files, datasets and training checkpoints are stored in `workspace/leflexitac/`, so they are still there after the container exits.
  - Uncomment `HF_TOKEN` and add your own if you want to upload to Hugging Face.

After initial setup, steps 3-5 should be run inside an interactive shell of the docker container:

```
ryzers run bash
```

---

### 2. USB device mapping

Your serial devices may change indexes in `/dev` between sessions or when you re-plug them. To save the hassle of trying to figure out the device index every time we can map them to consistent named pointers by their serial IDs.

1. **Record serial IDs**

   ```bash
   for d in /dev/ttyACM[0-9]*; do echo "$d $(udevadm info -q property -n $d | grep ID_SERIAL_SHORT)"; done
   ```

   To know which one is the leader and which one is the follower, unplug one arm and run it again: the one that disappeared is that arm.

   The FlexiTac board has no serial ID, get the `ID_PATH` of its USB port instead:

   ```bash
   udevadm info -q property -n /dev/ttyUSB0 | grep '^ID_PATH='
   ```

2. **Create or edit** `99-leflexitac.rules` with your favorite editor:

   ```bash
   sudo vim /etc/udev/rules.d/99-leflexitac.rules
   ```

   Add the following:

   ```ini
   SUBSYSTEM=="tty", ATTRS{serial}=="<leader-serial>",   SYMLINK+="ttyACM_leader"
   SUBSYSTEM=="tty", ATTRS{serial}=="<follower-serial>", SYMLINK+="ttyACM_follower"
   SUBSYSTEM=="tty", ENV{ID_PATH}=="<flexitac-id-path>", SYMLINK+="ttyUSB_flexitac"
   ```

   Replace `<leader-serial>` and `<follower-serial>` with the `ID_SERIAL_SHORT` values from step 1, and `<flexitac-id-path>` with the `ID_PATH` of the FlexiTac board. The FlexiTac name only works while the board stays in the same USB port.

3. **Reload rules & trigger udev**

   ```bash
   sudo udevadm control --reload-rules
   sudo udevadm trigger
   ```

Your USB serial ports should mount exactly as specified. E.g. the robot and teleop ports will be available as `/dev/ttyACM_follower` and `/dev/ttyACM_leader`, and the tactile sensor as `/dev/ttyUSB_flexitac`.

#### Camera

In the docker container, list the cameras (one line each):

```bash
ls /dev/v4l/by-id/*-video-index0
```

Set the variables used by the commands below. **Replace `<your-camera>` with the full path of your camera from the list above**, e.g. `/dev/v4l/by-id/usb-046d_C270_HD_WEBCAM_12345678-video-index0`:

```bash
CAMERA='{top: {"type": "opencv", "index_or_path": "<your-camera>", "backend": "V4L2", "width": 640, "height": 480, "fps": 30}}'
TACTILE='{primary: {"port": "/dev/ttyUSB_flexitac", "baud_rate": 2000000}}'
```

Set them again every time you open a new container shell.

---

### 3. Collecting dataset

In order to train the policy we will need data for our specific embodiment. We use an SO-101 setup with one C270 USB webcam and one FlexiTac sensor.

#### Calibration

Calibrate both arms. The calibration files are stored in `workspace/leflexitac/`, calibrate again even if you did it before with LeRobot outside of this container.

```bash
lerobot-calibrate \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm

lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM_leader \
    --teleop.id=leader_arm
```

#### Teleoperation (optional)

Before starting any data collection tasks you can make sure your setup works by running `lerobot-teleoperate`. We will re-use a lot of these parameters in `lerobot-record`.

The FlexiTac baseline is measured when a command starts: keep the gripper open and not touching anything every time you start `lerobot-teleoperate` or `lerobot-record`.

```bash
lerobot-teleoperate \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm \
    --robot.cameras="$CAMERA" \
    --robot.tactile_sensors="$TACTILE" \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM_leader \
    --teleop.id=leader_arm \
    --display_data=true
```

#### Tactile preview (optional)

You can preview the FlexiTac sensor on its own with:

```bash
flexitac-heatmap --port /dev/ttyUSB_flexitac
```

<img src="images/leflexitac_tactile_preview_so101.gif">

#### Record a dataset

Adjust dataset parameters like number of episodes or durations as needed for your task.

Set `dataset.push_to_hub=true` if you want to upload the dataset to Hugging Face.

```bash
lerobot-record \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm \
    --robot.cameras="$CAMERA" \
    --robot.tactile_sensors="$TACTILE" \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM_leader \
    --teleop.id=leader_arm \
    --dataset.repo_id=local/my_dataset \
    --dataset.num_episodes=50 \
    --dataset.episode_time_s=25 \
    --dataset.reset_time_s=15 \
    --dataset.single_task="insert the test tube into the rack" \
    --dataset.push_to_hub=false
```

You can later visualize individual episodes in your collected dataset, with the tactile map, using `lerobot_dataset_viz_tactile`. You can do this with local cached dataset.

```bash
python -m lerobot.scripts.lerobot_dataset_viz_tactile \
    --repo-id local/my_dataset \
    --episode-index 0
```

<img src="images/leflexitac_record_dataset_so101.gif">

### 4. Train a policy

Using the collected dataset you can use it to train a policy like [ACT](https://github.com/tonyzhaozh/act), Diffusion Policy or [SmolVLA](https://huggingface.co/lerobot/smolvla_base), with the tactile map as an extra input. The commands below use the training parameters of the [LeFlexiTac guide](https://tna001-ai.github.io/LeFlexiTac/docs.html), adjust them as required for your policy and dataset.

ACT:

```bash
lerobot-train \
    --dataset.repo_id=local/my_dataset \
    --policy.type=act \
    --policy.use_tactile=true \
    --policy.tactile_features='["observation.tactile.primary"]' \
    --policy.n_tactile_tokens=4 \
    --policy.push_to_hub=false \
    --output_dir=/ryzers/outputs/train/my_act \
    --batch_size=32
```

Diffusion Policy:

```bash
lerobot-train \
    --dataset.repo_id=local/my_dataset \
    --policy.type=diffusion \
    --policy.use_tactile=true \
    --policy.tactile_features='["observation.tactile.primary"]' \
    --policy.tactile_feature_dim=64 \
    --policy.resize_shape='[144,192]' \
    --policy.use_amp=true \
    --policy.frame_stride=3 \
    --policy.push_to_hub=false \
    --output_dir=/ryzers/outputs/train/my_dp \
    --batch_size=16 \
    --steps=200000
```

SmolVLA:

```bash
lerobot-train \
    --policy.path=lerobot/smolvla_base \
    --dataset.repo_id=local/my_dataset \
    --rename_map='{"observation.images.top": "observation.images.camera1"}' \
    --policy.empty_cameras=2 \
    --policy.use_tactile=true \
    --policy.tactile_features='["observation.tactile.primary"]' \
    --policy.n_tactile_tokens=4 \
    --policy.frame_stride=3 \
    --policy.push_to_hub=false \
    --output_dir=/ryzers/outputs/train/my_smolvla \
    --batch_size=64 \
    --steps=40000
```

### 5. Run inference

Use `lerobot-record` with `--policy.path` to deploy the trained policy. The dataset name must start with `eval_`, and `episode_time_s` has to be longer than the first inference (10 to 25 s). Change the name in `--dataset.repo_id` every time you run a command again, it fails if the dataset already exists.

**The follower moves by itself, and falls as soon as the command ends:** start from the folded rest pose, keep your hands away from the gripper and the follower's power supply within reach.

ACT:

```bash
lerobot-record \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm \
    --robot.cameras="$CAMERA" \
    --robot.tactile_sensors="$TACTILE" \
    --dataset.repo_id=local/eval_my_act \
    --dataset.num_episodes=1 \
    --dataset.episode_time_s=30 \
    --dataset.single_task="insert the test tube into the rack" \
    --dataset.push_to_hub=false \
    --policy.path=/ryzers/outputs/train/my_act/checkpoints/last/pretrained_model
```

Diffusion Policy:

```bash
lerobot-record \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm \
    --robot.cameras="$CAMERA" \
    --robot.tactile_sensors="$TACTILE" \
    --dataset.repo_id=local/eval_my_dp \
    --dataset.fps=10 \
    --dataset.num_episodes=1 \
    --dataset.episode_time_s=30 \
    --dataset.single_task="insert the test tube into the rack" \
    --dataset.push_to_hub=false \
    --policy.path=/ryzers/outputs/train/my_dp/checkpoints/last/pretrained_model \
    --policy.noise_scheduler_type=DDIM \
    --policy.num_inference_steps=16
```

SmolVLA needs the camera to be named `camera1`, set it first:

```bash
CAMERA1="${CAMERA/top:/camera1:}"
```

Then run:

```bash
lerobot-record \
    --robot.type=so_tactile_follower \
    --robot.port=/dev/ttyACM_follower \
    --robot.id=follower_arm \
    --robot.cameras="$CAMERA1" \
    --robot.tactile_sensors="$TACTILE" \
    --dataset.repo_id=local/eval_my_smolvla \
    --dataset.fps=10 \
    --dataset.num_episodes=1 \
    --dataset.episode_time_s=30 \
    --dataset.single_task="insert the test tube into the rack" \
    --dataset.push_to_hub=false \
    --policy.path=/ryzers/outputs/train/my_smolvla/checkpoints/last/pretrained_model
```

Observe your arm doing its tasks autonomously!

<img src="images/leflexitac_evaluating_act_policy_so101.gif">

Now you are well equipped to run the LeFlexiTac stack on your Strix Halo machine. Try tackling different tasks, collect more data or explore other policies - have fun!

## Troubleshooting

### Arms out of sync

If there's a big difference between movements of the leader and follower you can re-run calibration:

```bash
lerobot-calibrate --teleop.type=so101_leader --teleop.port=/dev/ttyACM_leader --teleop.id=leader_arm
lerobot-calibrate --robot.type=so_tactile_follower --robot.port=/dev/ttyACM_follower --robot.id=follower_arm
```

### Timeouts

If you run into motor bus timeout issues, you may need to increase the number of communication retries, here's a oneliner to make that change from an interactive session:

```bash
find . -type f -name "*.py" -exec sed -i.bak 's/num_retry: int = 0/num_retry: int = 10/g' {} +
```

### Weak or missing tactile signal

- Mount the FlexiTac pad on a rigid surface, a soft backing weakens the signal.
- Squeezing too hard can make the signal disappear. Close the gripper only as far as needed to hold the object, and restart the command to measure a new baseline.

### Camera issues

If the camera doesn't connect and you see something like:

```bash
RuntimeError: OpenCVCamera(/dev/video0) failed to set capture_width=640 (actual_width=640, width_success=False).
```

Make sure the camera configuration contains `"backend": "V4L2"`.

If `ryzers run` fails with `error gathering device information while adding custom device "/dev/video0": no such file or directory`, the camera is not the one that was plugged in when you built the image: run `ryzers build leflexitac` again.

Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
