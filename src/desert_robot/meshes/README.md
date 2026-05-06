# Meshes Directory

This directory is for optional 3D mesh files (.dae / .stl).

The robot currently uses primitive shapes (box, cylinder, sphere) defined
directly in the XACRO files, so no external meshes are required to run
the simulation.

## Optional meshes to add for better visuals

- `chassis.dae`   — Detailed chassis mesh
- `wheel.dae`     — Detailed wheel mesh  
- `gold_nugget.dae` — Gold nugget model (used in worlds)

## Creating meshes

You can create meshes in:
- Blender (free, export as .dae Collada)
- FreeCAD (mechanical design, export as .stl)
- OnShape (online, free tier)

## Using a mesh in XACRO

Replace the primitive geometry block with:
```xml
<geometry>
  <mesh filename="package://desert_robot/meshes/chassis.dae" scale="1 1 1"/>
</geometry>
```
