import json
from pathlib import Path

state_path = Path('data/state.json')
output_path = Path('app/public/data/cards.json')
state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {'cards': {}}
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps({'cards': list(state.get('cards', {}).values())}, ensure_ascii=False), encoding='utf-8')
print(f'exported {len(state.get("cards", {}))} cards to {output_path}')
