# PlaneToPBR — One-Click PBR Plane Generator for Blender

![Blender](https://img.shields.io/badge/Blender-5.1%2B-orange)
![License](https://img.shields.io/badge/License-GPL--3.0-blue)
![Status](https://img.shields.io/badge/status-active-success)
![Release](https://img.shields.io/github/v/release/ScarlettStudios/PlaneToPBR)

![PlaneToPBR Demo](assets/PlanetoPBR.gif)

PlaneToPBR is a free Blender extension that generates a **fully textured PBR plane from a single image in one click**.

Watch the full demo video here:
https://youtu.be/AtydKv722z8

The extension automatically generates and applies:

- Diffuse
- Normal
- Roughness
- Depth
- Prompt-based segmentation mask

This allows artists to quickly convert reference images into usable **3D textured geometry**.

Compatible with Blender 5.1 and newer. For Blender 4.2 to 5.0, use the
[v1.0.2 release](https://github.com/ScarlettStudios/PlaneToPBR/releases/tag/v1.0.2).

---

## Installation

1. Open **Blender**
2. Go to **Edit → Preferences**

![Preferences](assets/extention.png)

3. Click **Get Extensions**
4. Open the dropdown menu and select **Install from Disk**

![Install from Disk](assets/installDisk.png)

5. Select the `PlaneToPBR.zip` file

![Select Zip](assets/installZip.png)

6. Enable the extension after installation.

---

## Using PlaneToPBR

After installing, open the **PlaneToPBR panel** in the 3D viewport sidebar.

![Panel Location](assets/panel.png)

---
## UI Location

The panel is located in the **3D viewport sidebar**.

![UI Location](assets/ui.png)

---


### Step 1 — Enter Prompt

Optionally enter a prompt to guide the AI segmentation.

![Prompt Field](assets/prompt.png)

Example:

```
Windows
```

---

### Step 2 — Select Image

Click the file browser button and select your source image.

![File Browser](assets/selectFile.png)

Then choose the image file.

![Select Image](assets/file.png)

---

### Step 3 — Generate a Textured Plane

- **Generate Facade and PBR Maps** generates a facade and four aligned PBR maps. The facade becomes the plane's base color.
- **Generate PBR Maps from Image** generates four PBR maps from your source image and uses that image as the plane's base color.

Both actions send the selected image to FacadeMaker, then create the plane and material when the textures are ready.

---

## Generated Shader

The extension automatically builds a full **PBR shader network**.

![Shader Graph](assets/shaders.png)

---

## Geometry Setup

For best depth results, adjust modifiers:

- Subdivision
- Displacement

Example settings:

![Modifier Settings](assets/modifier.png)

---

## Network Usage

PlaneToPBR sends the selected image to a remote AI inference service hosted on Hugging Face in order to generate PBR texture maps.

Only the image selected by the user is transmitted.  
No Blender project data or personal information is collected or stored.


---

## AI Models

PlaneToPBR relies on several open-source AI models:

| Model | Purpose | Repository |
|------|------|------|
| **CLIPSeg** | Text-guided segmentation (mask generation) | https://github.com/timojl/clipseg |
| **Depth Anything V2 Small** | Depth estimation | https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf |
| **BuildingUV** | Single facade generation | https://github.com/ScarlettStudios/building_map_3d_inference |

## License

GPL-3.0-or-later
