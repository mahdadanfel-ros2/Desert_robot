# Textures for Desert World

## Required texture files

Place the following files in this directory:

### desert_heightmap.png
- Greyscale PNG image (512x512 or 1024x1024 recommended)
- White = high elevation, Black = low elevation
- Generates the dune terrain for `desert_dunes.world`
- You can generate one using: https://cpetry.github.io/TextureGenerator-Online/
  (Use "Perlin Noise" preset with scale ~3, for organic dune shapes)
- Or use any heightmap generator tool

### sand.jpg
- Sand/desert ground texture (diffuse)
- Any free desert sand texture (e.g., from ambientcg.com - "Ground Sand")

### sand_normal.jpg  
- Normal map for sand texture

### rock.jpg
- Rock/stone texture (diffuse) for rocky areas

### rock_normal.jpg
- Normal map for rock texture

## Quick start (no textures)
If you don't have textures yet, use `desert_flat.world` instead:
```bash
ros2 launch desert_robot simulation.launch.py world:=desert_flat.world
```
The flat world uses Gazebo built-in materials and requires no custom textures.

## Free texture sources
- https://ambientcg.com/ (CC0 license)
- https://polyhaven.com/textures (CC0 license)
- https://freepbr.com/ (Free tier available)
