# Silex

Silex est un petit langage de programmation expérimentale compilé vers C11. Le dépôt contient aussi un moteur physique 2D écrit entièrement en Silex et un script qui produit un exécutable Windows x86_64 natif.

## Contenu

- `compiler/silex.py` : lexer, parseur et générateur de C11.
- `engine/physics.sx` : moteur physique avec gravité, intégration, collisions entre deux corps et rebonds au sol.
- `examples/hello.sx` : exemple minimal.
- `tests/test_silex.py` : tests du compilateur et du moteur.
- `build.py` : compilation Linux et Windows.
- `dist/silex_physics.exe` : exécutable Windows x86_64.
- `dist/silex_physics_linux` : binaire Linux pour les tests locaux.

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

Le compilateur traduit le source en C11. La vérification de types finale est donc assurée par le compilateur C. Le langage ne possède pas encore de pointeurs, d'allocation dynamique, de modules ou de système de types avancé.

## Prérequis

Sur Debian ou Ubuntu :

```bash
sudo apt-get install python3 gcc gcc-mingw-w64-x86-64
```

Python 3 est nécessaire pour le compilateur Silex. Le EXE Windows produit ne nécessite pas Python sur la machine Windows.

## Build

Depuis ce dossier :

```bash
python3 -m unittest discover -s tests -v
python3 build.py
```

Le build génère :

- `generated/physics.c` ;
- `dist/silex_physics_linux` ;
- `dist/silex_physics.exe`.

Pour produire uniquement le EXE Windows :

```bash
python3 build.py --skip-linux
```

Pour compiler manuellement une source Silex :

```bash
python3 compiler/silex.py engine/physics.sx -o generated/physics.c
x86_64-w64-mingw32-gcc -std=c11 -O2 generated/physics.c -o dist/silex_physics.exe
```

## Moteur physique

Le programme simule deux corps circulaires avec :

- une gravité de `9.81` ;
- une intégration d'Euler avec un pas de temps de `0.016` ;
- une collision corps-corps avec séparation des positions et impulsion ;
- une collision avec le sol avec restitution et amortissement horizontal ;
- une impression de l'état initial et final.

Exécution du binaire Linux de vérification :

```bash
./dist/silex_physics_linux
```

Le EXE Windows est un binaire PE32+ console x86_64. Il a été cross-compilé depuis Linux ; il n'a pas été exécuté sur Windows dans cet environnement.
