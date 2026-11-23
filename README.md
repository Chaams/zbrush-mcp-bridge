# zbrush-mcp-bridge

Serveur **MCP** pour le maillon **ZBrush** d'une chaîne de création de jeu : sculpture haute résolution → asset optimisé pour le moteur.

ZBrush ne se pilote pas en ligne de commande comme Blender ou Unreal. Ce projet travaille donc sur ce qui sort de ZBrush :
l'**OBJ exporté** (un asset par SubTool / groupe).

| Outil MCP | Rôle |
|---|---|
| `analyze_export(obj_path, unit_scale)` | Triangles (quads et n-gons triangulés), UV, matériaux, dimensions de chaque SubTool |
| `validate_export(obj_path, profile)` | Valide chaque SubTool (mobile / pc / hero) avec [game-asset-validator](https://github.com/Chaams/game-asset-validator) |
| `decimation_plan(obj_path, profile)` | Calcule le % de décimation pour entrer dans le budget, ou indique qu'une **retopologie** est nécessaire |

```bash
pip install -r requirements.txt
pytest -v          # 13 tests, 100 % hors ligne
python -m src.server
```

## Honnêteté sur ce qui est testé
- **Testé** : l'analyse OBJ et le calcul de décimation (tests unitaires, sans ZBrush).
- **Non testé** : le gabarit de ZScript renvoyé par `decimation_plan` n'a pas été exécuté dans ZBrush (non installé dans
  l'environnement de création). Les chemins d'interface (`Zplugin:Decimation Master:…`) varient selon les versions :
  vérifiez-les, puis chargez le script via *ZScript > Load*.
- Une décimation extrême (au-delà de 99,9 %) est refusée : le plan recommande alors une retopologie plus un bake de normal map.

Étape suivante de la chaîne : [blender-mcp-pipeline](https://github.com/Chaams/blender-mcp-pipeline) → [unreal-mcp-bridge](https://github.com/Chaams/unreal-mcp-bridge).
