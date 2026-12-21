# Silex

Silex est un petit langage de programmation expérimentale compilé vers C11. Le dépôt contient un moteur physique 2D graphique écrit en Silex, avec une simulation d’eau en heightfield, des gouttes et des interactions à la souris. Le build produit un exécutable Windows x86_64 natif.

## Contenu

- `compiler/silex.py` : lexer, parseur et générateur de C11.
- `compiler/runtime.c` : runtime graphique Win32/GDI et fallback headless.
- `engine/physics.sx` : éditeur graphique 2D avec simulation d’eau et barre d’outils.
- `engine/console_physics.sx` : ancien moteur physique console.
- `examples/hello.sx` : exemple minimal.
- `tests/test_silex.py` : tests du compilateur, du runtime et des moteurs.
- `build.py` : compilation Linux et Windows.
- `dist/silex_physics.exe` : exécutable Windows x86_64 graphique.
- `dist/silex_physics_linux` : binaire Linux headless pour les tests locaux.

## Langage

Silex utilise une syntaxe proche du C, avec le mot-clé `fn` pour les fonctions et `let` pour les variables.

```silex
struct Body {
    float x;
    float y;
};

fn float distance(float ax, float ay, float bx, float by) {
    let float dx = bx - ax;
    let float dy = by - ay;
    return sqrt(dx * dx + dy * dy);
}

fn int main() {
    let Body body;
    body.x = 1.0;
    body.y = 2.0;
    sx_print_float(distance(body.x, body.y, 0.0, 0.0));
    sx_print("\n");
    return 0;
}
```

Fonctionnalités actuelles :

- types `int`, `float`, `bool`, `string` et structures définies par l'utilisateur ;
- tableaux de taille fixe et accès par index ;
- fonctions, paramètres et valeurs de retour ;
- `if`, `else if`, `else`, `while`, `for`, `return`, `break` et `continue` ;
- opérateurs arithmétiques, comparaisons, `&&`, `||`, `!` et affectation ;
- commentaires `//` et `/* ... */` ;
- fonctions d'affichage `sx_print`, `sx_print_int`, `sx_print_float` et `sx_print_bool` ;
- fonctions mathématiques C comme `sqrt` et `fabs`.

Fonctions graphiques disponibles :

- `sx_window_create`, `sx_window_should_close`, `sx_window_begin_frame` et `sx_window_end_frame` ;
- `sx_draw_rect`, `sx_draw_circle`, `sx_draw_line`, `sx_draw_text`, `sx_draw_int` et `sx_draw_float` ;
- `sx_rgb`, `sx_sleep`, `sx_mouse_clicked`, `sx_mouse_released`, `sx_mouse_down`, `sx_mouse_x` et `sx_mouse_y`.

Le compilateur traduit le source en C11 et insère le runtime. La vérification de types finale est donc assurée par le compilateur C. Le langage ne possède pas encore de pointeurs, d'allocation dynamique, de modules ou de système de types avancé.

## Prérequis

Sur Debian ou Ubuntu :

```bash
sudo apt-get install python3 gcc gcc-mingw-w64-x86-64
```

Python 3 est nécessaire pour le compilateur Silex. Le EXE Windows produit ne nécessite ni Python ni bibliothèque graphique externe sur la machine Windows : il utilise les APIs système `user32` et `gdi32`.

## Build

Depuis ce dossier :

```bash
python3 -m unittest discover -s tests -v
python3 build.py
```

Le build génère :

- `generated/physics.c` ;
- `dist/silex_physics_linux` ;
- `dist/silex_physics.exe`, qui remplace l'ancien EXE console.

Pour produire uniquement le EXE Windows :

```bash
python3 build.py --skip-linux
```

Pour compiler manuellement une source Silex :

```bash
python3 compiler/silex.py engine/physics.sx -o generated/physics.c
x86_64-w64-mingw32-gcc -std=c11 -O2 generated/physics.c -lgdi32 -luser32 -o dist/silex_physics.exe
```

## Éditeur graphique et simulation d'eau

Le programme ouvre une fenêtre de `960 x 640` pixels sous Windows avec une barre d'outils en haut. Choisis un outil, puis clique dans la zone de simulation :

- **Eau** : ajoute une impulsion et une vague à la colonne cliquée ;
- **Cube** : pose jusqu'à `16` cubes dynamiques soumis à la gravité, au vent, à l'eau et aux collisions ;
- **Ressort** : pose jusqu'à `8` ressorts rebondissants pour les gouttes et les cubes ;
- **Vent** : fais un clic-glisser pour définir la vitesse et la direction du vent ; la valeur en `m/s` et l'angle en degrés sont affichés dans la barre ;
- **Terre** : pose jusqu'à `32` blocs avec restitution et friction de terre ;
- **Sable** : pose jusqu'à `32` blocs avec restitution et friction de sable.

La simulation conserve la surface d'eau de `120` colonnes, la propagation des vagues et les impacts des gouttes. Le vent influence les gouttes, les cubes et la surface de l'eau. Les blocs Terre et Sable ont des collisions et des frottements différents.

Le rendu utilise un double buffer GDI pour limiter le scintillement. Sous Linux ou sans session graphique Windows, le runtime exécute les `240` premières frames en mode headless afin de valider la simulation.

Lancement sous Windows depuis PowerShell :

```powershell
.\silex_physics.exe
```

Exécution du binaire Linux de vérification :

```bash
./dist/silex_physics_linux
```

Le EXE Windows est un binaire PE32+ x86_64 lié à `GDI32.dll` et `USER32.dll`. Il a été cross-compilé depuis Linux ; il n'a pas été exécuté sur Windows dans cet environnement.
