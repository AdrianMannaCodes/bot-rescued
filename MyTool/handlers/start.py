import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path.home() / "Desktop" / "Lambda Calculus"))

from vkbottle import Bot
from vkbottle.bot import Message
from asyncio import create_task as f
import module

PENDING_LC: dict[int, dict] = {}

def _looks_like_lambda(text: str) -> bool:
  clean = module.normalize_lambda(text).strip()
  if not clean or clean.startswith("/"):
    return False
  has_lambda_syntax = any(
    tok in clean for tok in ("λ", "(", ")", "=", ";")
  ) or clean == "env"
  if not has_lambda_syntax:
    return False
  try:
    first_stmt = clean.split(";")[0].split("//")[0].strip()
    if first_stmt == "env":
      return True
    if "=" in first_stmt:
      _, rhs = first_stmt.split("=", 1)
      module.parse(rhs.strip())
      return True
    module.parse(first_stmt)
    return True
  except Exception:
    return False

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
  # 1. Reply handler when waiting for an undefined variable (e.g., x = ?)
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

  # 2. Auto-evaluate any valid Lambster Calculus expression without /lambda prefix
  bot.on.message(func=lambda m: _looks_like_lambda(m.text or ""))(
    lambda m: f(m.answer(_eval_vk_lambda(m.text or "", {}, m.peer_id)))
  )

