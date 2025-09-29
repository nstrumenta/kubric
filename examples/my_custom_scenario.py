#!/usr/bin/env python3
# Copyright 2024 The Kubric Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0

"""
Custom scenario template with MCAP integration - modify this for your specific simulation needs
"""

import logging
import numpy as np
import kubric as kb
from kubric.renderer.blender import Blender as KubricRenderer
from kubric.simulator.pybullet import PyBullet as KubricSimulator

# Check for MCAP availability
try:
    from mcap.writer import Writer as McapWriter
    MCAP_AVAILABLE = True
except ImportError:
    McapWriter = None
    MCAP_AVAILABLE = False

logging.basicConfig(level="INFO")

# Simple workaround - patch the blender.py file temporarily to use EEVEE
import kubric.renderer.blender
import types

def create_patched_init():
    # Get the original init method
    orig_method = kubric.renderer.blender.Blender.__init__
    
    def patched_init(self, scene, scratch_dir=None, adaptive_sampling=False, 
                     use_denoising=True, samples_per_pixel=128, 
                     background_transparency=False, verbose=False, 
                     custom_scene=None, motion_blur=None):
        import tempfile
        import os
        import bpy
        from kubric.renderer import blender_utils
        
        self.scratch_dir = tempfile.mkdtemp() if scratch_dir is None else scratch_dir
        self.ambient_node = None
        self.ambient_hdri_node = None
        self.illum_mapping_node = None
        self.bg_node = None
        self.bg_hdri_node = None
        self.bg_mapping_node = None
        self.verbose = verbose

        # Clear and reset scene
        self.clear_and_reset_blender_scene(self.verbose, custom_scene=custom_scene)
        self.blender_scene = bpy.context.scene

        # Use EEVEE instead of CYCLES
        bpy.context.scene.render.engine = "BLENDER_EEVEE"
        self.use_gpu = False  # EEVEE doesn't use GPU same way

        blender_utils.activate_render_passes(normal=True, optical_flow=True, segmentation=True, uv=True)
        self._setup_scene_shading()

        self.adaptive_sampling = adaptive_sampling
        self.use_denoising = use_denoising
        self.samples_per_pixel = samples_per_pixel
        self.background_transparency = background_transparency

        self.exr_output_node = blender_utils.set_up_exr_output_node(motion_blur=motion_blur)

        self.post_processors = {
            "image": [],
            "segmentation": [],
            "forward_flow": [],
            "backward_flow": [],
            "depth": [],
            "normal": [],
            "object_coordinates": [],
            "uv": [],
        }

        self._setup_compositor_shading()
        super(kubric.renderer.blender.Blender, self).__init__(scene)
    
    return patched_init

# Apply the patch
kubric.renderer.blender.Blender.__init__ = create_patched_init()

# --- Create scene and attach renderer/simulator
scene = kb.Scene(resolution=(256, 256))
scene.frame_end = 48   # 2 seconds at 24fps
scene.frame_rate = 24
scene.step_rate = 240  # High-resolution physics
renderer = KubricRenderer(scene)

# Setup MCAP writer if available
mcap_writer = None
mcap_file_path = "output/my_custom_scenario.mcap"
if MCAP_AVAILABLE:
    mcap_file = open(mcap_file_path, "wb")
    mcap_writer = McapWriter(mcap_file)
    logging.info(f"MCAP writer initialized - simulation data will be recorded to {mcap_file_path}")
else:
    logging.warning("MCAP not available - only visual rendering will be performed")

simulator = KubricSimulator(scene, mcap_writer=mcap_writer)

# --- Setup environment
scene += kb.Cube(name="floor", scale=(5, 5, 0.1), position=(0, 0, -0.1), static=True)
scene += kb.DirectionalLight(name="sun", position=(-2, -1, 4), look_at=(0, 0, 0), intensity=1.5)
scene.camera = kb.PerspectiveCamera(name="camera", position=(4, -2, 3), look_at=(0, 0, 0))

# --- Add your custom scenario here ---
# Example: Create a tower of blocks that falls down
rng = np.random.default_rng(42)  # Reproducible randomness

for i in range(5):
    # Stack cubes on top of each other
    cube = kb.Cube(
        name=f"cube_{i}",
        scale=(0.3, 0.3, 0.3),
        position=(0, 0, 0.3 * (i + 0.5)),  # Stack vertically
        material=kb.PrincipledBSDFMaterial(color=kb.random_hue_color(rng=rng))
    )
    scene += cube

# Add a sphere to knock down the tower
sphere = kb.Sphere(
    name="wrecking_ball",
    scale=0.2,
    position=(-2, 0, 1),
    velocity=(5, 0, 0),  # Fast horizontal velocity
    material=kb.PrincipledBSDFMaterial(color=(0.8, 0.1, 0.1))  # Red
)
scene += sphere

# --- Execute simulation and render
logging.info("Starting physics simulation...")
animation, collisions = simulator.run()

if MCAP_AVAILABLE:
    logging.info(f"Simulation complete - {len(collisions)} collisions recorded in MCAP file")
    mcap_file.close()
else:
    logging.info(f"Simulation complete - {len(collisions)} collisions detected")

logging.info("Starting rendering...")
renderer.save_state("output/my_custom_scenario.blend")
frames_dict = renderer.render()
kb.write_image_dict(frames_dict, "output")

logging.info("Custom scenario complete! Check the output/ directory.")
if MCAP_AVAILABLE:
    logging.info("Files created:")
    logging.info(f"  - {mcap_file_path} (simulation data)")
    logging.info("  - output/frame_*.png (rendered frames)")  
    logging.info("  - output/my_custom_scenario.blend (Blender scene)")
    logging.info("")
    logging.info("To analyze the MCAP data, run:")
    logging.info(f"  python examples/analyze_mcap.py {mcap_file_path}")