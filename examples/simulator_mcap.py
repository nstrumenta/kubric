"""
Modified version of examples/simulator.py to demonstrate MCAP integration.

This example shows how to generate an MCAP file containing simulation data
alongside the traditional visual rendering.
"""

import logging
import numpy as np
import kubric as kb
from kubric.renderer.blender import Blender as KubricBlender
from kubric.simulator.pybullet import PyBullet as KubricSimulator

# Check for MCAP availability
try:
    from mcap.writer import Writer as McapWriter
    MCAP_AVAILABLE = True
except ImportError:
    McapWriter = None
    MCAP_AVAILABLE = False

logging.basicConfig(level="INFO")  # < CRITICAL, ERROR, WARNING, INFO, DEBUG

# --- create scene and attach a renderer and simulator
scene = kb.Scene(resolution=(256, 256))
scene.frame_end = 48   # < numbers of frames to render
scene.frame_rate = 24  # < rendering framerate
scene.step_rate = 240  # < simulation framerate
renderer = KubricBlender(scene)

# Setup MCAP writer if available
mcap_writer = None
if MCAP_AVAILABLE:
    mcap_file = open("output/simulator_data.mcap", "wb")
    mcap_writer = McapWriter(mcap_file)
    logging.info("MCAP writer initialized - simulation data will be recorded")
else:
    logging.warning("MCAP not available - only visual rendering will be performed")

simulator = KubricSimulator(scene, mcap_writer=mcap_writer)

# --- populate the scene with objects, lights, cameras
scene += kb.Cube(name="floor", scale=(3, 3, 0.1), position=(0, 0, -0.1),
                 static=True)
scene += kb.DirectionalLight(name="sun", position=(-1, -0.5, 3),
                             look_at=(0, 0, 0), intensity=1.5)
scene.camera = kb.PerspectiveCamera(name="camera", position=(2, -0.5, 4),
                                    look_at=(0, 0, 0))

# --- generates spheres randomly within a spawn region
spawn_region = [[-1, -1, 0], [1, 1, 1]]
rng = np.random.default_rng()
for i in range(8):
  velocity = rng.uniform([-1, -1, 0], [1, 1, 0])
  material = kb.PrincipledBSDFMaterial(color=kb.random_hue_color(rng=rng))
  sphere = kb.Sphere(name=f"ball_{i}", scale=0.1, velocity=velocity, material=material)
  scene += sphere
  kb.move_until_no_overlap(sphere, simulator, spawn_region=spawn_region)

# --- executes the simulation (and store keyframes)
logging.info("Starting physics simulation...")
animation, collisions = simulator.run()

if MCAP_AVAILABLE:
    logging.info(f"Simulation complete - {len(collisions)} collisions recorded in MCAP file")
    mcap_file.close()
else:
    logging.info(f"Simulation complete - {len(collisions)} collisions detected")

# --- renders the output
logging.info("Starting rendering...")
renderer.save_state("output/simulator.blend")
frames_dict = renderer.render()
kb.write_image_dict(frames_dict, "output")

logging.info("Rendering complete!")
if MCAP_AVAILABLE:
    logging.info("Files created:")
    logging.info("  - output/simulator_data.mcap (simulation data)")
    logging.info("  - output/frame_*.png (rendered frames)")
    logging.info("  - output/simulator.blend (Blender scene)")