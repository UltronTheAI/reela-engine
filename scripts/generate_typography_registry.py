from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[1]))
from reela.typography_registry import write_registry
write_registry(Path(__file__).parents[1]/'typography.json')
print('styles=50')
