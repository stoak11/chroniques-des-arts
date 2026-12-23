# Recherche — génération d'illustrations pour le Codex

> Rapport de veille (décembre 2026) + décision de production.
> Question posée : les planches générées font « trop IA ». Que dit l'état de l'art, et
> que peut-on faire sans budget API ?

## 1. Diagnostic honnête du problème

Le rendu « IA » ne vient pas du sujet mais de la **technique de rendu**. Un modèle
texte→image code les valeurs par des **dégradés lisses** ; une gravure les code par la
**densité de traits** (tailles-douces : traits parallèles, serrés dans les ombres,
croisés dans les noirs profonds). Aucun adjectif dans un prompt ne corrige ça : le
modèle lisse.

Deuxième cause, mesurée chez nous : les planches du livre sont en **321×576 px**
(web), là où une pleine page A5 en 300 dpi demande ≈ 1748×2480 px. Une image trop
petite, agrandie, devient molle — et le mou se lit comme « synthétique ».

Troisième cause : le provider d'images actuel est un modèle généraliste sans
conditionnement de style fort. Chaque planche réinvente son rendu.

## 2. Ce que dit l'état de l'art

### Les techniques, de la plus efficace à la plus gadget

| Technique | Efficacité pour verrouiller un style | Outils |
|---|---|---|
| **LoRA de style entraîné sur 20-40 images** | Très élevée — la seule qui tienne la hachure sur 50+ planches | `fal-ai/flux-2-trainer`, `flux-lora-fast-training`, `ostris/flux-dev-lora-trainer` (Replicate), ai-toolkit |
| **Post-traitement commun du lot** (seuil/tramage + grain papier) | Élevée, et sous-estimée : c'est ce qui tue le lissage | n'importe quel pipeline image |
| **ControlNet** (canny/depth/pose) | Élevée pour la structure, nulle pour le style | SDXL ControlNet, FLUX multi-reference |
| **Référence de style par image** (SREF / multi-ref) | Moyenne à bonne : donne la famille de texture, pas la micro-structure du trait | FLUX.2 pro/max (8 réf.), Recraft V4 Styles (1-10 réf.), Nano Banana Pro (3 réf.) |
| **IP-Adapter / InstantStyle** | Moyenne, avec fuite de contenu (le sujet de la référence s'invite) | ComfyUI |
| **Édition instructionnelle** (Kontext) | Élevée pour garder un visage, moyenne pour le style, dérive en multi-tours | FLUX.1 Kontext, gpt-image-edit |
| **Dreambooth complet** | Sur-apprend sur 20 images, disproportionné | ai-toolkit, Kohya |

### Pièges documentés

- **Dérive entre lots** : modèles qui changent de version, seeds différents, prompts
  reformulés. Parade : version figée, poids de LoRA constant, prompt-ancre verbatim,
  mesure de similarité de style (CSD) contre une image-ancre, **et** une passe de
  post-traitement identique pour tout le lot.
- **Faux texte / cartouche** : les modèles dessinent l'écriture comme une texture. Les
  negative prompts ne suffisent pas (FLUX ignore les négatifs, guidance distillée).
  Parade : décrire positivement « aucun texte, aucun cartouche, aucun cadre », puis
  **recadrer** — c'est ce que fait `tools/engrave.py`.
- **Hachures qui partent en gris** : rendu « vieux papier + dégradé » au lieu de tailles
  douces. Parade : LoRA maison + passe de seuil/tramage.
- **Upscaling destructeur** : un upscaler génératif ou un denoise avant agrandissement
  mange les traits de 1 px — et ça ne revient pas. Parade : Lanczos ou tiled upscale à
  denoise ≤ 0,22-0,25, jamais de denoise avant l'agrandissement.
- **Licences** : FLUX.2 [klein] 4B est Apache 2.0 (commercial) ; [dev]/[klein] 9B non
  commerciaux en self-host ; beaucoup de LoRA publics (Civitai) interdisent la vente
  d'images. À auditer avant un livre vendu.

### Prix indicatifs (décembre 2026)

| Poste | Coût |
|---|---|
| Entraînement LoRA de style (FLUX.2 klein 4B) | ≈ 6,40 $ les 1 000 pas (`flux-2-trainer`) ; 2 $ (`flux-lora-fast-training`) |
| Inférence avec LoRA | 0,012–0,035 $ / mégapixel |
| Référence de style sans entraînement (Recraft V4) | 0,035 $/image |
| Nano Banana Pro | 0,134 $/image (1-2K) |
| Budget réaliste pour 60 planches × 5 candidats | ≈ 10 $ + 6,40 $ d'entraînement |

## 3. Décision prise

**Contrainte : aucune clé API payante, gratuit uniquement.** Donc la voie « LoRA »
— la seule qui verrouille vraiment la hachure — est écartée pour l'instant.
Elle reste accessible plus tard : le corpus est déjà prêt
(`data/illustration/dataset/`, 58 gravures en niveaux de gris, ≥ 900 px).

Ce qu'on fait à la place, et qui est réutilisable tel quel si on entraîne un LoRA
plus tard :

1. **Corpus de style constitué** : `press/` → `data/illustration/dataset/` (58 images,
   niveaux de gris, ≥ 900 px) + planche-contact de contrôle (`contact.png`).
2. **Gravure déterministe** (`tools/engrave.py`) : la valeur est codée par la densité de
   traits (trame à 45°, croisée dans les ombres), papier repris d'une planche de
   référence, rognage de bordure, filet simple. Même entrée + mêmes paramètres = même
   planche. C'est la passe commune qui assure la cohérence du lot.
3. **Ancrage de style au moment de la génération** : jusqu'à 3 gravures de `press/`
   passées en références, prompt décrit positivement, « aucun texte, aucun cartouche,
   aucun cadre ».
4. **Plans et cartes en procédural**, pas en génératif : le vectoriel est éditable,
   régénérable depuis un JSON, et n'a aucun rendu « IA » — voir l'atlas (`data/atlas/`,
   `tools/make_plans.py`).

### Ce qu'on ne peut pas avoir sans LoRA

- La fidélité de micro-structure (angle, croisement, épaisseur des tailles) : on
  s'en approche par le tramage, on ne la « verrouille » pas.
- La résolution native : la génération sort ≈ 1 Mpx (736×1344 dans notre cas), donc
  une planche pleine page est un agrandissement. Acceptable en regard d'une vue à 40 cm,
  insuffisant pour un tirage soigné.
- Le tri visuel reste humain : prévoir 10-15 % de rejets (mains, faux cartouche,
  hachures qui partent en gris).

## 3bis. Où entraîner, comment rejouer, comment imprimer (2e volet de la veille)

**Entraînement sans GPU local** (ta machine : 2 cœurs, 6 Go, aucun GPU) :

| Service | Endpoint | Prix | Notes |
|---|---|---|---|
| fal (itération) | `fal-ai/flux-lora-fast-training` | 2 $ / 1 000 steps, 4 images minimum | le moins cher pour balayer 500/1 000/2 000 steps |
| fal (FLUX 3 Klein base) | `blackforestlabs/flux-3/klein/base/trainer` | 0,0043 $/step → 4,30 $ / 1 000 | résolutions 512/768/1024 |
| fal (FLUX.2 dev 32B) | `fal-ai/flux-2-trainer` | 0,0064 $/step → 6,40 $ / 1 000 | dataset 9-50 images, captions obligatoires |
| Replicate | `ostris/flux-dev-lora-trainer`, `replicate/fast-flux-trainer` | ≈ 1,40 $ le run de 1 000 steps | **version du modèle épinglable** → reproductibilité réelle |
| RunPod (ai-toolkit) | Pod RTX 4090 | 0,89 $/h (0,34 $/h Community) | run mesuré 3/12/2026 : FLUX.2 klein 4B, 24 images, 43 min, **0,69 $**, LoRA de 92 Mo |
| Civitai | orchestration | ≈ 2 000 Buzz pour FLUX.1 | prix en Buzz, pas en dollars ; modération des uploads |
| Together AI | — | — | **n'entraîne pas de LoRA d'image** : inutile ici |

**Licence — le piège qui coûte cher** : FLUX.1 [dev] et FLUX.2 [dev] sont sous licence
*non commerciale* ; qu'un trainer annonce des « droits commerciaux » ne couvre que son
propre contrat, pas la licence des poids. Pour un livre vendu : FLUX.2 [klein]
(Apache 2.0) ou SDXL (OpenRAIL++-M), ou une licence BFL payante.

**Reproductibilité** : le seed ne suffit pas. Le tuple rejouable est
`seed + prompt + scale + steps + guidance + endpoint + hash du LoRA`. fal ne permet pas
d'épingler une version d'endpoint (Replicate, si) → télécharger le `.safetensors` et
archiver son SHA-256, sinon une planche ne se rejoue pas six mois plus tard.

**Impression** : à 300 dpi, A5 = 1748×2480 px, A4 = 2480×3508 px, plus 3 mm de fond
perdu par côté. Une image de 1 024 px ne fait que 8,7 cm de large à 300 dpi : mieux vaut
générer au bon ratio puis n'agrandir que de ×1,2 à ×1,7, **en déterministe**
(Real-ESRGAN / Spandrel, `tile_pad` 32-64) et finir par un Lanczos aux dimensions
exactes. Les upscalers créatifs (Magnific Creative, Clarity, SUPIR) repeignent la
micro-texture : sur des hachures, c'est une destruction, pas une amélioration.

**Contrôles qualité d'un lot** (ce qui a été implémenté) : pHash pour les
quasi-doublons, variance du laplacien pour le flou, statistiques de luminance pour les
planches lavées ou bouchées, et une **signature d'orientation de gradient** comparée au
centroïde des planches de référence pour détecter une dérive de style. L'état de l'art
utilise des embeddings profonds (DINOv2 / CLIP, cosinus ≥ 0,80) et un OCR (PaddleOCR)
pour le texte parasite — hors budget ici, la signature légère joue le même rôle en
triage, et l'œil tranche.

## 4. Mesure du pipeline (preuve, pas promesse)

`tools/qc_lot.py` compare la signature de style d'un lot au corpus `press/` (cosinus,
1,0 = identique au centroïde) :

| Lot | Cosinus minimum | Cosinus moyen |
|---|---|---|
| Images brutes du générateur | 0,933 | **0,960** |
| Après `tools/engrave.py` | 0,966 | **0,982** |

Le tramage ne se contente pas d'embellir : il **resserre la distribution** (le minimum
passe de 0,933 à 0,966, c'est-à-dire qu'aucune planche ne « décroche » plus du style de
la maison) et il est déterministe, donc la cohérence est reproductible.

## 4bis. Mesure faite sur fal-ai/flux-lora : le poids du LoRA est décisif

Test contrôlé du 16/12/2026, même prompt, même seed (1002), même modèle de base :

| poids du LoRA | résultat observé |
|---|---|
| **0,90** | **le style ne mord pas du tout** — rendu couleur lisse, peinture numérique, exactement le « trop IA » qu'on veut fuir |
| 1,20 / 1,60 | (en cours d'évaluation, compromis recherché) |
| **2,00** | **gravure franche** : noir et blanc, hachures fines, taille-douce, papier ; mais l'anatomie souffre (une main devient bancale) |

Contrôle sans LoRA, prompt de style explicite (« wood engraving, cross-hatched lines, aged paper ») :
le modèle de base **imite** la gravure vue de loin — hachures et papier présents, mais teinte ocre et
dégradés lisses. C'est le faux que l'œil repère.

Conclusion de méthode : la recommandation courante « 0,7-0,9 pour ne pas casser l'anatomie »
**ne s'applique pas à ce corpus** (58 images 1024×576, partiellement générées). Sur un corpus aussi
petit et peu contrasté, il faut monter le poids pour que le style existe, et accepter de retoucher
l'anatomie. À refaire avec le corpus des maîtres (100 gravures du domaine public en 1920 px).

## 5. Sources principales

- BFL — entraînement FLUX.2 klein, prompting, multi-référence, tarifs : https://docs.bfl.ai/flux_2/flux2_klein_training · https://docs.bfl.ai/guides/prompting_edit_multi_ref · https://docs.bfl.ai/quick_start/pricing
- fal.ai — `flux-2-trainer`, `flux-lora-fast-training`, `flux-2/lora` : https://fal.ai/models/fal-ai/flux-2-trainer · https://fal.ai/models/fal-ai/flux-lora-fast-training
- Replicate — `ostris/flux-dev-lora-trainer` : https://replicate.com/ostris/flux-dev-lora-trainer/train
- Recraft V4 Styles : https://www.recraft.ai/docs/api-reference/models/recraft-v4-styles
- Google — style customization, release notes (retrait du tuning Imagen) : https://cloud.google.com/vertex-ai/generative-ai/docs/image/style-customization
- OpenAI gpt-image-2 : https://platform.openai.com/docs/models/gpt-image-2
- Midjourney — style reference / omni reference : https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference
- Benchmarks 2026 : ViStoryBench (CVPR 2026) · StyleDoctor (CVPR 2026)
- Photo-to-wood-engraving (SDXL + ControlNet + LoRA gravure) : https://github.com/outrightmental/photo-to-wood-engraving
- LoRA gravure publics : cross-hatch engraving (SDXL), Gustave Doré (FLUX/SDXL)
