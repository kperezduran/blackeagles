# 📋 Guidelines IA — Génération de Modules Odoo 17 Community

## 1. Références de Base

- **Version Odoo** : 17.0 Community ([Github](https://github.com/odoo/odoo))
- **Objectif** : Générer des modules Odoo autonomes ou des extensions/modifications de workflows dépendant de modules core.

---

## 2. Structure Standard d’un Module

Respecter la structure suivante pour chaque module généré :

my_module/
│
├── manifest.py
├── models/
│ └── *.py
├── controllers/
│ └── *.py
├── views/
│ └── *.xml
├── static/
│ └── src/
│ ├── js/
│ └── css/
├── security/
│ └── *.csv
├── data/
│ └── *.xml
└── wizards/
└── *.py

---

## 3. __manifest__.py

- Déclarer toutes les dépendances nécessaires dans `depends`.
- Rédiger une description claire et précise.
- Remplir toutes les métadonnées (auteur, licence, version…).
- Catégoriser correctement le module.

---

## 4. Héritages et Extensions

### a. QWeb

- Utiliser les balises `<xpath>` pour cibler les éléments à modifier, jamais de duplication de code.
- Privilégier `<t t-extend="template_name">` pour surcharger les templates.
- Toujours cibler les templates par `t-name` ou structure stable.

### b. Models (Python)

- Étendre avec `_inherit` plutôt qu’override complet.
- Maintenir la compatibilité multi-inheritance.
- Pour un module autonome, ne référencer que les modèles du core explicitement listés dans les dépendances.

### c. Controllers (Python)

- Étendre via `_inherit` ou ajout de nouveaux endpoints (routes).
- Documenter chaque modification de sécurité (authentification, droits d’accès).

### d. Javascript (OWL)

- Étendre les composants OWL par `extends` ou injection de props.
- Placer le JS dans `/static/src/js/`.
- Utiliser uniquement les APIs publiques OWL.
- Écrire le code en ES6.

---

## 5. Gestion des Dépendances

- **Module autonome** : ne dépend que de `base` (sauf cas particulier).
- **Extension** : documenter et référencer explicitement dans le manifest les modules nécessaires.

---

## 6. Qualité et Conventions

- Suivre [PEP8](https://peps.python.org/pep-0008/) pour Python, [ESLint](https://eslint.org/) pour JS.
- Ajouter des commentaires explicatifs sur les héritages ou parties complexes.
- Intégrer des tests (unitaires, d’intégration) si possible.
- Gérer les droits d’accès via les groupes de sécurité Odoo.

---

## 7. Exemples de Prompts pour l’IA

### a. Module Autonome

> Crée un module Odoo 17 Community nommé `my_custom_widget` qui ajoute un modèle `my.widget` (name, description), une vue form, une vue tree et un menu, sans dépendance autre que `base`.

### b. Extension de Workflow

> Modifie le workflow de validation des factures (module `account`) pour ajouter un contrôle personnalisé lors de la validation, en respectant les héritages QWeb, models et controllers.

---

## 8. Livrables Attendus

- Un dossier complet, prêt à copier dans `/addons/`
- Un manifest complet et à jour
- Un README explicatif optionnel

---

## 9. Ressources

- [Odoo 17 Documentation](https://www.odoo.com/documentation/17.0/fr/)
- [OWL (Odoo Web Library)](https://github.com/odoo/owl)
- [Odoo Community Association Modules](https://github.com/OCA)

---

## 10. Rappels Importants

- Toujours privilégier l’héritage/l’extension à la modification directe du core.
- Respecter la modularité pour garantir la compatibilité et la maintenabilité.
