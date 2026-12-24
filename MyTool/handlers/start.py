import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path.home() / "Desktop" / "Lambda Calculus"))
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Text
from vkbottle.bot import Message
from asyncio import create_task as f
import module

PENDING_LC: dict[int, dict] = {}


def _eval_vk_lambda(raw_code: str, preset_inputs: dict[str, str], peer_id: int) -> str:
  normalized_code = module.normalize_lambda(raw_code)
  env = module.build_default_env()

  for k, v in preset_inputs.items():
    env[k] = module.evaluate(module.parse(module.normalize_lambda(v)), env)

  class NeedInput(Exception):
    def __init__(self, var_name: str):
      self.var_name = var_name

  def vk_on_input(var_name: str) -> str:
    raise NeedInput(var_name)

  try:
    results = module.run_source(normalized_code, env=env, on_input=vk_on_input)
    PENDING_LC.pop(peer_id, None)
    out = "\n".join(results) if results else "(no output)"
    if normalized_code != raw_code:
      return f"{normalized_code}\n→ {out}"
    return out
  except NeedInput as req:
    PENDING_LC[peer_id] = {
      "code": normalized_code,
      "inputs": preset_inputs,
      "waiting": req.var_name,
    }
    return f"{req.var_name} = ?"
  except Exception as exc:
    PENDING_LC.pop(peer_id, None)
    return f"Error: {exc}"


async def registerhandlers(bot: Bot):
  kb = Keyboard(one_time=False, inline=False)
  kb.add(Text("games", payload={"action": "category", "value": "games"}))
  kb.add(Text("education", payload={"action": "category", "value": "education"}))
  kb.add(Text("podcast", payload={"action": "category", "value": "podcast"}))
  mainkb = kb.get_json()
  
  bot.on.message(text="menu")(
    lambda m: f(m.answer("Panel of controls. Pick a command. Don't spam", keyboard=mainkb))
  )

  bot.on.message(text="/lambda <expr>")(
    lambda m, expr: f(m.answer(_eval_vk_lambda(expr, {}, m.peer_id)))
  )

  bot.on.message(func=lambda m: m.peer_id in PENDING_LC and not (m.text or "").startswith("/"))(
    lambda m: f(
      m.answer(
        _eval_vk_lambda(
          PENDING_LC[m.peer_id]["code"],
          {
            **PENDING_LC[m.peer_id]["inputs"],
            PENDING_LC[m.peer_id]["waiting"]: (m.text or "").strip(),
          },
          m.peer_id,
        )
      )
    )
  )
