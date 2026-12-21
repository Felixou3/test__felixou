# Silex

Silex est un petit langage de programmation expérimentale compilé vers C11. Le dépôt contient un bac à sable 2D inspiré de Sandcastle, écrit en Silex, avec construction de château, terrain de sable, eau, vent et outils physiques. Le build produit la simulation Windows et un compilateur Silex Windows natif.

## Contenu

- `compiler/silex.py` : lexer, parseur et générateur de C11 en Python.
- `compiler/native_compiler.c` : compilateur Silex natif en C.
- `compiler/runtime.c` : runtime graphique Win32/GDI et fallback headless.
- `compiler/runtime_embedded.h` : runtime embarqué dans le compilateur natif.
- `engine/physics.sx` : bac à sable Sandcastle 2D avec barre d’outils.
- `engine/console_physics.sx` : ancien moteur physique console.
- `examples/hello.sx` : exemple minimal.
- `tests/` : tests du compilateur Python, du compilateur natif, du runtime et des moteurs.
- `build.py` : compilation de la simulation et du compilateur natif pour Linux et Windows.
- `dist/silex_physics.exe` : EXE Windows de la simulation Sandcastle.
- `dist/silex_compiler.exe` : EXE Windows du compilateur Silex natif.
- `dist/silex_physics_linux` et `dist/silex_compiler_linux` : binaires Linux de vérification.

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
- fonctions mathématiques C comme `sqrt`, `fabs` et `atan2`.

Fonctions graphiques disponibles :

- `sx_window_create`, `sx_window_should_close`, `sx_window_begin_frame` et `sx_window_end_frame` ;
- `sx_draw_rect`, `sx_draw_circle`, `sx_draw_line`, `sx_draw_text`, `sx_draw_int` et `sx_draw_float` ;
- `sx_rgb`, `sx_sleep`, `sx_mouse_clicked`, `sx_mouse_released`, `sx_mouse_down`, `sx_mouse_x` et `sx_mouse_y`.

Le compilateur Python et le compilateur natif traduisent le source en C11 et insèrent le runtime. La vérification de types finale est assurée par le compilateur C. Le langage ne possède pas encore de pointeurs, d'allocation dynamique, de modules ou de système de types avancé.

## Prérequis

Sur Debian ou Ubuntu :

```bash
sudo apt-get install python3 gcc gcc-mingw-w64-x86-64
```

Python 3 est nécessaire pour le compilateur Python et `build.py`. Les EXE Windows produits ne nécessitent pas Python sur la machine Windows. La simulation utilise les APIs système `user32` et `gdi32`.

## Build

Depuis ce dossier :

```bash
python3 -m unittest discover -s tests -v
python3 build.py
```

Le build régénère `compiler/runtime_embedded.h` et produit :

- `generated/physics.c` ;
- `dist/silex_physics_linux` ;
- `dist/silex_physics.exe`, qui remplace l'ancien EXE de simulation ;
- `dist/silex_compiler_linux` ;
- `dist/silex_compiler.exe`.

Pour produire uniquement les EXE Windows :

```bash
python3 build.py --skip-linux
```

Pour compiler manuellement la simulation :

```bash
python3 compiler/silex.py engine/physics.sx -o generated/physics.c
x86_64-w64-mingw32-gcc -std=c11 -O2 generated/physics.c -lgdi32 -luser32 -o dist/silex_physics.exe
```

## Compilateur Silex natif

Le compilateur natif embarque le runtime Silex. Sous Windows, il peut générer du C ou appeler un compilateur C installé :

```powershell
silex_compiler.exe engine\physics.sx -o physics.c
silex_compiler.exe engine\physics.sx -o physics.exe
```

Pour produire directement `physics.exe`, le compilateur recherche `gcc.exe`, `clang.exe` ou `cl.exe` dans le `PATH`. Sans compilateur C disponible, utilise `-o physics.c` puis compile le fichier généré avec MinGW ou MSVC. Le compilateur natif est un traducteur basé sur les tokens ; le compilateur C effectue la validation finale.

## Bac à sable Sandcastle 2D

Le programme ouvre une fenêtre de `960 x 640` pixels sous Windows avec une barre d'outils en haut. Un petit château en sable est présent au démarrage. Choisis un outil, puis clique dans la zone de simulation :

- **Eau** : ajoute une vague ; l'eau en surplus érode le sable ;
- **Cube** : pose jusqu'à `16` cubes dynamiques soumis à la gravité, au vent, à l'eau et aux collisions ;
- **Ressort** : pose jusqu'à `8` ressorts rebondissants pour les gouttes et les cubes ;
- **Vent** : fais un clic-glisser pour définir la vitesse et la direction ; les valeurs en `m/s` et en degrés sont affichées dans la barre ;
- **Terre** : pose jusqu'à `32` blocs avec restitution et friction de terre ;
- **Sable** : modelise le terrain de sable et pose un bloc de sable.

Le terrain utilise `120` colonnes de sable avec hauteur. Les pentes supérieures à la limite provoquent des avalanches, et l'eau en surplus érode progressivement le sable. La simulation conserve aussi la surface d'eau, les impacts des gouttes, les collisions avec les blocs et l'influence du vent.

Le rendu utilise un double buffer GDI pour limiter le scintillement. Sous Linux ou sans session graphique Windows, le runtime exécute les `240` premières frames en mode headless afin de valider la simulation.

Lancement de la simulation sous Windows depuis PowerShell :

```powershell
.\silex_physics.exe
```

Exécution des binaires Linux de vérification :

```bash
./dist/silex_physics_linux
./dist/silex_compiler_linux examples/hello.sx -o /tmp/hello.c
```

Les EXE Windows sont des binaires PE32+ x86_64 cross-compilés depuis Linux. Ils n'ont pas été exécutés sur Windows dans cet environnement ; le compilateur natif Linux a été testé sur la simulation complète.
