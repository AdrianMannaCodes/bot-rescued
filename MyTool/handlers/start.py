import sys
import time
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path.home() / "Desktop" / "Lambda Calculus"))

from vkbottle import Bot
from asyncio import create_task as f
import module

ALLOWED_CHAT_IDS: set[int] = set()

PENDING_LC: dict[int, dict] = {}
PENDING_NEWENV: dict[tuple[int, int], dict] = {}
CUSTOM_ENV: dict[tuple[int, str], dict] = {}

BATTERY_DURATION = 25 * 3600  # 25 hours in seconds
BATTERY_START = time.time()

_battery_rem = lambda: max(0.0, BATTERY_DURATION - (time.time() - BATTERY_START))
_battery_dead = lambda: _battery_rem() <= 0
_battery_msg = lambda rem=_battery_rem: (
  "λ 🪫 [░░░░░░░░░░] 0% — Battery dead (25h elapsed). Owner must restart Lambda to recharge!"
  if rem() <= 0 else (
    lambda pct=round((rem() / BATTERY_DURATION) * 100), hrs=int(rem() // 3600), mins=int((rem() % 3600) // 60): (
      f"{'λ 🔋' if pct > 20 else '🪫'} [{'█' * round(pct / 10)}{'░' * (10 - round(pct / 10))}] {pct}% ({hrs}h {mins:02d}m left of 25h)"
    )
  )()
)

_allowed = lambda uid, pid: (
  False if uid <= 0 else (
    (not ALLOWED_CHAT_IDS or pid in ALLOWED_CHAT_IDS) if pid > 2_000_000_000 else (pid == uid)
  )
)

_purge = lambda: [CUSTOM_ENV.pop(k, None) for k in [k for k, v in CUSTOM_ENV.items() if v["expires_at"] <= time.time()]]

_extra_defs = lambda pid: (
  _purge(),
  {v["env_key"]: v["code"] for (p, _), v in CUSTOM_ENV.items() if p == pid},
)[1]

def _looks_like_lambda(text: str) -> bool:
  clean = module.normalize_lambda(text).strip()
  if not clean or clean.startswith("/"):
    return False
  if clean not in ("env", "coin") and not any(tok in clean for tok in ("(", ")", "λ", "=", ";")) and not clean.startswith("import "):
    return False
  try:
    first_stmt = clean.split(";")[0].split("//")[0].strip()
    if first_stmt in ("env", "coin") or first_stmt.startswith("import "):
      return True
    if "=" in first_stmt and not first_stmt.lstrip().startswith("("):
      _, rhs = first_stmt.split("=", 1)
      module.parse(rhs.strip())
      return True
    module.parse(first_stmt)
    return True
  except Exception:
    return False

def _callable_prog(cmd_src: str, arg_str: str) -> str:
  stmts = [s.strip() for s in module.normalize_lambda(cmd_src).strip().split(";") if s.strip()]
  if not arg_str:
    return "; ".join(stmts)
  last = stmts[-1]
  if "=" in last and not last.lstrip().startswith("("):
    lhs, rhs = last.split("=", 1)
    stmts[-1] = f"{lhs.strip()} = ({rhs.strip()} {arg_str})"
    stmts.append(lhs.strip())
  else:
    stmts[-1] = f"({last} {arg_str})"
  return "; ".join(stmts)

def _eval_lc(raw_code: str, preset_inputs: dict[str, str], peer_id: int, extra_defs: dict[str, str] | None = None) -> str:
  normalized = module.normalize_lambda(raw_code)
  env = module.build_default_env()

  if extra_defs:
    for k, expr_src in extra_defs.items():
      norm_def = module.normalize_lambda(expr_src)
      if ";" not in norm_def:
        env[k] = module.evaluate(module.parse(norm_def), env)

  for k, v in preset_inputs.items():
    norm_v = module.normalize_lambda(v).strip()
    if any(ch in norm_v for ch in ("(", ")", "λ")):
      env[k] = module.evaluate(module.parse(norm_v), env)
    elif norm_v in env:
      env[k] = env[norm_v]
    else:
      env[k] = module.Var(norm_v.replace(" ", "⠀"))

  class NeedInput(Exception):
    def __init__(self, var_name: str):
      self.var_name = var_name

  try:
    results = module.run_source(normalized, env=env, on_input=lambda var: (_ for _ in ()).throw(NeedInput(var)))
    PENDING_LC.pop(peer_id, None)
    out = "\n".join(results) if results else "(no output)"
    return f"{normalized}\n→ {out}" if (normalized != raw_code and ";" not in raw_code) else out
  except NeedInput as req:
    PENDING_LC[peer_id] = {
      "code": normalized,
      "inputs": preset_inputs,
      "waiting": req.var_name,
      "extra_defs": extra_defs or {},
    }
    return req.var_name if req.var_name.endswith("?") else f"{req.var_name} = ?"
  except Exception as exc:
    PENDING_LC.pop(peer_id, None)
    return f"Error: {exc}"

def _start_newenv(raw_args: str, uid: int, pid: int) -> str:
  if not _allowed(uid, pid):
    return "⛔ Available only in subcommunity chats or your own DM."
  _purge()
  text = module.normalize_lambda(raw_args).strip()
  if not text:
    return "Usage: /newenv <name_or_/name> = <stmt1>; <stmt2>; ..."

  if "=" in text:
    name, expr_src = text.split("=", 1)
  else:
    parts = text.split(None, 1)
    if len(parts) < 2:
      return "Usage: /newenv <name_or_/name> = <stmt1>; <stmt2>; ..."
    name, expr_src = parts[0], parts[1]

  trigger = name.strip().lower()
  env_key = trigger.lstrip("/")
  expr_src = expr_src.strip()

  if not env_key or not env_key.isascii() or not env_key.isalnum():
    return "Error: Command name must be letters/digits (with optional leading '/')."

  if expr_src == "nil":
    return f"🗑️ Deleted {trigger}." if CUSTOM_ENV.pop((pid, trigger), None) else f"{trigger} does not exist."

  try:
    stmts = [s.strip() for s in expr_src.split(";") if s.strip()]
    if not stmts:
      raise module.LambdaCalculusError("Empty expression")
    for s in stmts:
      if s.startswith("import "):
        mod_name = s[7:].strip()
        if mod_name not in module.BUILTIN_MODULES:
          raise module.LambdaCalculusError(f"Unknown module '{mod_name}'")
        continue
      rhs = s.split("=", 1)[1].strip() if ("=" in s and not s.lstrip().startswith("(")) else s
      module.parse(rhs)
  except Exception as exc:
    return f"Error in expression: {exc}"

  PENDING_NEWENV[(uid, pid)] = {"trigger": trigger, "env_key": env_key, "code": expr_src}
  return f"⏳ How many hours should {trigger} live? (1–24)"

def _finish_newenv(reply_text: str, uid: int, pid: int) -> str:
  pending = PENDING_NEWENV.get((uid, pid))
  if not pending:
    return ""
  try:
    hours = int(reply_text.strip())
  except ValueError:
    return "Please enter a whole number of hours from 1 to 24."
  if not (1 <= hours <= 24):
    return "Hours must be between 1 and 24."

  PENDING_NEWENV.pop((uid, pid), None)
  CUSTOM_ENV[(pid, pending["trigger"])] = {
    "env_key": pending["env_key"],
    "code": pending["code"],
    "expires_at": time.time() + hours * 3600,
    "created_by": uid,
  }
  return f"✅ Saved {pending['trigger']} for {hours}h (in {'this subcommunity' if pid > 2_000_000_000 else 'your DM'})."

def _match_cmd(text: str, uid: int, pid: int) -> tuple[dict, str] | None:
  if not _allowed(uid, pid):
    return None
  _purge()
  parts = text.strip().split(None, 1)
  if not parts:
    return None
  entry = CUSTOM_ENV.get((pid, parts[0].lower()))
  return (entry, parts[1].strip() if len(parts) > 1 else "") if entry else None

async def registerhandlers(bot: Bot):
  bot.on.message(func=lambda m: m.from_id > 0 and (m.text or "").strip().lower() == "/battery")(
    lambda m: f(m.answer(_battery_msg()))
  )

  bot.on.message(func=lambda m: _battery_dead() and m.from_id > 0)(
    lambda m: f(m.answer("🪫 Battery dead (25h elapsed). Owner must restart the bot to recharge!"))
  )

  bot.on.message(func=lambda m: (m.text or "").startswith("/newenv"))(
    lambda m: f(m.answer(_start_newenv((m.text or "")[7:], m.from_id, m.peer_id)))
  )

  bot.on.message(func=lambda m: (m.from_id, m.peer_id) in PENDING_NEWENV and not (m.text or "").startswith("/"))(
    lambda m: f(m.answer(_finish_newenv(m.text or "", m.from_id, m.peer_id)))
  )

  bot.on.message(func=lambda m: _match_cmd(m.text or "", m.from_id, m.peer_id) is not None)(
    lambda m: (
      lambda entry, arg_str: f(
        m.answer(_eval_lc(_callable_prog(entry["code"], arg_str), {}, m.peer_id, extra_defs=_extra_defs(m.peer_id)))
      )
    )(*_match_cmd(m.text or "", m.from_id, m.peer_id))
  )

  bot.on.message(func=lambda m: m.peer_id in PENDING_LC and m.from_id > 0 and not (m.text or "").startswith("/"))(
    lambda m: f(
      m.answer(
        _eval_lc(
          PENDING_LC[m.peer_id]["code"],
          {**PENDING_LC[m.peer_id]["inputs"], PENDING_LC[m.peer_id]["waiting"]: (m.text or "").strip()},
          m.peer_id,
          extra_defs=PENDING_LC[m.peer_id].get("extra_defs"),
        )
      )
    )
  )

  bot.on.message(func=lambda m: m.from_id > 0 and _looks_like_lambda(m.text or ""))(
    lambda m: f(
      m.answer(_eval_lc(m.text or "", {}, m.peer_id, extra_defs=_extra_defs(m.peer_id) if _allowed(m.from_id, m.peer_id) else {}))
    )
  )


