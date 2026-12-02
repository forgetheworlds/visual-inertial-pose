# appearances/

## Licence: Apache-2.0

The two protos in `protos/` and every texture under `protos/textures/` are
unchanged copies from the Webots distribution and are redistributed under the
Apache License, version 2:

| | |
| --- | --- |
| Upstream | https://github.com/cyberbotics/webots |
| Revision | tag `R2025a`, commit `c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b` |
| Upstream path | `projects/appearances/protos/` |
| Licence text | `licenses/Apache-2.0.txt` in the repository root |

Each `.proto` keeps its upstream `# license:` header. The textures carry no
header; they are covered by the same licence. Every file's content hash equals
the upstream blob at the tag (`THIRD_PARTY_NOTICES.md`).

## What is here

| Path | |
| --- | --- |
| `protos/Plaster.proto`, `protos/textures/plaster/` | the plaster material the scored world uses for its walls and ceiling |
| `protos/Parquetry.proto`, `protos/textures/parquetry/` | the parquetry material of the floor. The proto is a template that selects one of four variants at load time; the world uses the default (`mosaic`), and all fourteen textures are carried so the proto works unchanged |

The parent project vendored a larger set of appearance protos; its record is
`scenarios/missions/common/PROVENANCE.md`. Only the two the scored world
`scenarios/missions/dev/dev-a-single/world.wbt` loads are carried here.
