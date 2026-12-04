# Site personnel de Lucien Hennecart

Site statique publié à l'adresse <https://hennlu.github.io/>, à partir de la
branche `main` avec GitHub Pages.

## Structure

- `index.html` et `index-fr.html` : accueils anglais et français, à mettre à jour ensemble.
- `styles.css` : présentation commune ; conserver le bandeau horizontal et la page en une colonne.
- `assets/mathjax-config.js` : délimiteurs mathématiques communs ; MathJax est chargé sur les pages qui en ont besoin.
- Autres pages HTML : exposés, enseignements, séminaires, musique et projet ANR.
- PDF et images : documents publiés ; conserver leurs chemins pour ne pas casser les liens existants.
- `_archive/legacy/` : anciens modèles et sauvegardes, exclus de GitHub Pages.
- `_maintenance/content-review.md` : liste des compléments de contenu à fournir.

## Vérification avant publication

```bash
python -m pip install -r _maintenance/requirements.txt
python _maintenance/check_site.py --refresh-assets
git diff --check
```

Le contrôle examine la syntaxe HTML, les titres et métadonnées, les identifiants,
les liens et ancres internes, les images, les listes de publications bilingues
et les versions des ressources. Il fonctionne aussi avec un checkout partiel
dans lequel Git connaît les PDF sans les avoir téléchargés.

L'option `--refresh-assets` renouvelle les paramètres de cache à partir du contenu
de la feuille de style et de la configuration MathJax. Cela évite de mélanger
une nouvelle page avec une ancienne feuille de style conservée par le navigateur.
Sans cette option, le contrôle ne modifie aucun fichier.

Pour examiner le site localement : `python -m http.server 8000`, puis ouvrir
`http://localhost:8000/` sur le même ordinateur. Après publication, contrôler les
deux accueils, une page annexe et le résultat du déploiement GitHub Pages.
