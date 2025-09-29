#!/usr/bin/env python3
"""
Example script demonstrating how to use Kubric simulation with MCAP file generation.

This script creates a simple physics simulation and writes the simulation data 
(object states and collisions) to an MCAP file while also rendering the visual output.
"""

import logging
import numpy as np
import kubric as kb
from kubric.renderer.blender import Blender as KubricBlender
from kubric.simulator.pybullet import PyBullet as KubricSimulator

try:
    from mcap.writer import Writer as McapWriter
    MCAP_AVAILABLE = True
except ImportError:
    MCAP_AVAILABLE = False
    print("Warning: MCAP not available. Install with: pip install mcap")

logging.basicConfig(level="INFO")

def main():
    # --- create scene and attach a renderer and simulator
    scene = kb.Scene(resolution=(256, 256))
    scene.frame_end = 48   # < numbers of frames to render
    scene.frame_rate = 24  # < rendering framerate
    scene.step_rate = 240  # < simulation framerate
    
    renderer = KubricBlender(scene)
    
    # Setup MCAP file if available
    mcap_file = None
    mcap_writer = None
    
    if MCAP_AVAILABLE:
        mcap_file = "output/simulation.mcap"
        mcap_writer = McapWriter(open(mcap_file, "wb"))
        print(f"MCAP output will be written to: {mcap_file}")
    
    # Create simulator with MCAP writer
    simulator = KubricSimulator(scene, mcap_writer=mcap_writer, mcap_file=mcap_file)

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
        sphere = kb.Sphere(name=f"sphere_{i}", scale=0.1, velocity=velocity, material=material)
        scene += sphere
        kb.move_until_no_overlap(sphere, simulator, spawn_region=spawn_region)

    # --- executes the simulation (and store keyframes + MCAP data)
    print("Running simulation...")
    animation, collisions = simulator.run()
    
    if MCAP_AVAILABLE and mcap_file:
        print(f"Simulation data written to MCAP file: {mcap_file}")
        print(f"Collisions detected: {len(collisions)}")
        
        # Close the MCAP file
        mcap_writer._file.close()

    # --- renders the output
    print("Rendering frames...")
    renderer.save_state("output/simulation.blend")
    frames_dict = renderer.render()
    kb.write_image_dict(frames_dict, "output")
    
    print("Simulation and rendering complete!")
    print(f"Visual output written to: output/")
    if MCAP_AVAILABLE:
        print(f"MCAP file: {mcap_file}")

if __name__ == "__main__":
    main()