# Vanilla asset rules and QA

- Extract version-pinned official assets on the GitHub runner. Check the client digest and keep original files outside Git and published artifacts. Do not pack vanilla source textures into distributable scene files.
- Use official models and blockstates for non-cube geometry and official item and environment assets when relevant. The Bridge cube set uses the baseline face mapping and nearest-neighbor shader. Use the project's asset_master importer for additional authored dependencies. Missing vanilla assets block Minecraft output.
- Reject Textureless, invented texture stand-ins, and stretched cube UVs in Minecraft production. Check UV orientation, one-block scale, face textures, foliage and biome tint against the reference. Document approximations in lighting and water.
- Review the six baseline stills in Approach, Drop and Crossing order. Check block contact, feet, outfit, camera continuity, and a short native motion sequence. Use small GitHub still and frame batches for review. Approval is required before FINAL.
