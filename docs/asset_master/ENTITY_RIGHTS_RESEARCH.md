# Entity assets and version compatibility — Phase 2

Checked 2026-12-15 (Asia/Bangkok). This is targeted research, not a new takeover.
The supplied `minecraft-assets-26.4.zip` was unavailable; no count, CRC, audio
completeness, or compatibility result is asserted for that ZIP.

## Matching entity source

[InventivetalentDev/minecraft-entity-models](https://github.com/InventivetalentDev/minecraft-entity-models)
matches the reported 26.1.2 dataset: its publisher reports 283 model files,
173 animation files, 405 clips (87 native, 318 sampled), and 141 block entries.
Those are publisher counts, not a downloaded inventory. No licence grant was
found in the inspected repository root/README. No model asset was downloaded.

The documented format contains named layers, a parent/child cube hierarchy,
texture locations/dimensions, UV origins, and default transforms. Rotations use
radians. Optional cube growth/mirroring and render passes need explicit handling.
Animation channels are position, rotation and scale; clips use seconds, looping,
and linear/Catmull–Rom interpolation. Scale values are additive deltas. Each frame
starts from the default pose. These clips do not provide a complete behavioural
state machine; visibility and renderer-driven motion can remain outside them.

**Proposed adapter:** preserve the hierarchy as rigid parts, validate texture/UV
and target bones, then bake selected channels. Do not silently map this schema to
Bedrock `.geo.json` or claim that loading JSON creates a finished Blender rig.

## 26.1.2 → 26.4 is a per-asset check

The official [26.2 release notes](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-2)
document migration of beds, signs and hanging signs from entity models to block
models, including texture/atlas changes. The official
[26.4 release notes](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-4)
state resource-pack version 104.0 and new Frostbite entity textures.

Consequently, a version label alone cannot validate interchangeability. Proposed
checks for each selected model are exact texture path and dimensions, UV coverage,
adult/baby hierarchy, expected layers, matching animation bone names, and one
actual posed Blender render. Route newer bed/sign definitions through BLOCK_MASTER.
Do not assume a 26.1.2 dataset contains later entities. This is an engineering
inference from the documented changes, not a completed compatibility test.

## Rights decision for this project

The [Minecraft EULA](https://www.minecraft.net/en-us/eula) reserves distribution
of Mojang content unless permission applies. The
[Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines)
permit qualifying freely viewable gameplay/usage videos, including ad revenue
with sufficient original contribution. That permission does not establish a
blanket grant to publish raw textures, models, sounds or a converted asset library.
The audio section also requires appropriate rights for the audio used.

Decision: retain the new ZIP and extracted vanilla-derived models as **rights not
yet cleared** until their provenance and applicable permission are evidenced.
An extractor's code licence, or public GitHub availability, does not resolve
rights to every extracted game asset. No new approval is requested: the existing
free/authorised production route continues.

[Null-MC/Textureless](https://github.com/Null-MC/Textureless) declares CC0, with
[LICENSE.txt](https://github.com/Null-MC/Textureless/blob/main/LICENSE.txt) retained
in the project. Use the checked pack's actual content with its provenance. CC0
does not clear unrelated third-party rights. The local download receipt records
v115 SHA-256 `f9c21380ee4b2f9bf08fb6d0d54eb3b388007be1e4bd5b717fee34803166ffcb`.
This establishes the existing candidate's provenance, not visual equivalence to
the vanilla reference or permission to relabel a different archive as CC0.

## Immediate production selection

- VIDEO 06, shot 06.11 (frames 388–416): the existing Textureless zombie texture is
  available. Compare its UV to the current authored zombie before fetching any
  model pack. Adult/baby proportions remain an independent visual check.
- VIDEO 05, shot 05.14: local left/right chest textures are available. The source
  action destroys the far chest section; an opening-lid animation is unnecessary.
- VIDEO 07–12: preserve the six existing drafts in `specs/originals_07_12.json`.
  Their cartoon hero/chicken/wolf need authored acting controls; imported vanilla
  entities must not replace the intended drawn character style.
- The companion demand manifest records only selected existing files, hashes,
  dimensions, and absent requirements. It copies no asset archive and makes no
  conversion, reuse-speed, render-speed or final-quality claim.

## Evidence and limits

Read the current project knowledge master and existing original scripts/rigs.
No raw entity dataset, audio library, or game client was downloaded. No render
was performed for this research. Research start was not separately clocked, so
no research-duration or credit estimate is invented. Local selection/hash probe
duration is measured in the companion manifest. The next proof uses the existing
authored hero and CC0 piston/lever textures; successful build is not visual QA.
