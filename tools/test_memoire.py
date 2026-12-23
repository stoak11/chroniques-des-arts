from pathlib import Path
import subprocess,sys
script=Path(__file__).with_name('memoire.py')
def ask(*args):return subprocess.check_output([sys.executable,str(script),*args],text=True)
assert script.exists(), 'outil de reprise absent'
s=ask('gouvernance','naturels');assert '8243' in s and 'les vivants consultent' in s and 'presque toujours' in s
assert 'Graine' in ask('premier retour')
assert 'Naturels' in ask('reprise')
assert 'Hautes-Cimes' not in ask('canon','naturels')
r=ask('auteur','Tève');assert 'très haché' in r and 'chroniques longues' in r and 'non tranché' in r, r
assert 'très haché' not in ask('canon','Tève')
assert 'chroniques longues' not in ask('auteur','sanscorrespondance')
assert 'memoire.py auteur' in ask('reprise')
print('Reprise, gouvernance, Graine, retours d’auteur et séparation des pistes : OK')
