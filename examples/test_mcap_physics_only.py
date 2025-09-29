#!/usr/bin/env python3

"""
Simple test script for MCAP integration with PyBullet physics simulation only.
This avoids the complexity of the Blender renderer and focuses on the MCAP data capture.
"""

import os
import sys
import tempfile
import logging

# Add kubric to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import kubric as kb
from kubric.simulator import PyBullet

# Try importing MCAP
try:
    from mcap.writer import Writer as McapWriter
    MCAP_AVAILABLE = True
    print("✓ MCAP library available")
except ImportError:
    McapWriter = None
    MCAP_AVAILABLE = False
    print("⚠ MCAP library not available - simulation will run without data recording")

logging.basicConfig(level="INFO")

def main():
    print("🚀 Starting MCAP Physics-Only Test")
    
    # Create scene with physics but no renderer
    scene = kb.Scene(resolution=(256, 256))
    scene.frame_end = 24   # 1 second at 24fps
    scene.frame_rate = 24
    scene.step_rate = 240  # High-resolution physics
    
    # Setup MCAP writer if available
    mcap_writer = None
    mcap_file_path = "output/physics_only_test.mcap"
    if MCAP_AVAILABLE:
        mcap_file = open(mcap_file_path, "wb")
        mcap_writer = McapWriter(mcap_file)
        logging.info(f"MCAP writer initialized - physics data will be recorded to {mcap_file_path}")
    
    # Initialize physics simulator (without renderer)
    simulator = PyBullet(scene, mcap_writer=mcap_writer)
    
    # Add a ground plane
    ground = kb.Cube(name="ground", 
                     scale=(10, 10, 0.1), 
                     position=(0, 0, -0.05),
                     mass=0,  # Static object
                     restitution=0.8)
    ground.material = kb.FlatMaterial(color=(0.5, 0.5, 0.5, 1))
    scene += ground
    
    # Add some dynamic objects
    for i in range(3):
        cube = kb.Cube(name=f"cube_{i}",
                      scale=(0.2, 0.2, 0.2),
                      position=(i * 0.5 - 0.5, 0, 2 + i * 0.5),
                      mass=1.0,
                      restitution=0.7)
        cube.material = kb.FlatMaterial(color=(1, 0, 0, 1))
        scene += cube
        
        # Add a sphere too
        sphere = kb.Sphere(name=f"sphere_{i}",
                          scale=(0.15, 0.15, 0.15),
                          position=(i * 0.5 - 0.5, 0.5, 3 + i * 0.5),
                          mass=0.8,
                          restitution=0.9)
        sphere.material = kb.FlatMaterial(color=(0, 1, 0, 1))
        scene += sphere
    
    # Run physics simulation
    print(f"🎯 Running physics simulation for {scene.frame_end} frames...")
    simulator.run()
    
    # Close MCAP writer if used
    if MCAP_AVAILABLE and mcap_writer:
        mcap_writer.finish()
        mcap_file.close()
        print(f"✅ MCAP data saved to: {mcap_file_path}")
        
        # Provide analysis suggestions
        print("\n📊 To analyze the recorded data:")
        print(f"   python examples/analyze_mcap.py {mcap_file_path}")
    
    print("🎉 Physics simulation with MCAP integration completed successfully!")

if __name__ == "__main__":
    main()