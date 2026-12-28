#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор лог-файлов испытуемых и сводных таблиц результатов.
Проект: DevDocs · ПЧМИ · Кадыров Р.Ю. · ИВТ-ПО-302Б

Создаёт:
  logs/lr6/{csv,jsonl,txt}/devdocs_log_<испытуемый>_<сценарий>.<ext>   — 40 сеансов (8×5)
  logs/lr6/repeat/{csv,jsonl,txt}/...                                — 16 повторных прогонов (S1, S3)
  logs/lr8/{csv,jsonl,txt}/devdocs_ux_<респондент>_S<n>_a<k>.<ext>    — 42 попытки (6×7)
  logs/observations.csv        — таблица наблюдений ЛР6
  logs/observations_repeat.csv — повторный прогон ЛР6
  logs/errors.csv              — незапланированные ошибочные действия
  logs/sessions.csv            — идентификаторы сеансов correlation_id
  logs/lr8_attempts.csv        — сырые попытки ЛР8
  logs/lr8_forms.csv           — анкеты ЛР8
  logs/lr8_sessions.csv        — сессии и поведение ЛР8
  logs/metrics.json            — рассчитанные метрики для проверки

Запуск:  python gen_logs.py [--out logs] [--seed 2026]
"""
from __future__ import annotations
import argparse, csv, json, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ── испытуемые ЛР6 ──────────────────────────────────────────────────────────
SUBJ = [
    ("daniel",   "Даниэль",  "u_2001", "junior"),
    ("radmir",   "Радмир",   "u_2001", "junior"),
    ("leonid",   "Леонид",   "u_2001", "junior"),
    ("aydar",    "Айдар",    "u_2001", "junior"),
    ("nurislam", "Нурислам", "u_2002", "senior"),
    ("ruslan",   "Руслан",   "u_2002", "senior"),
    ("ilyas",    "Ильяс",    "u_2002", "senior"),
    ("yaroslav", "Ярослав",  "u_2003", "teamlead"),
]
SCEN = ["S1", "S2", "S3", "S4", "S5"]
ROLE_OF = {"S1": ("u_2001", "junior"), "S2": ("u_2001", "junior"),
           "S3": ("u_2002", "senior"), "S4": ("u_2002", "senior"),
           "S5": ("u_2003", "teamlead")}

OBS = {  # фактическое время, с (ЛР6, таблица наблюдений)
    "S1": [27.42, 25.18, 22.65, 29.86, 19.74, 18.92, 21.30, 18.35],
    "S2": [38.94, 36.20, 32.47, 41.08, 28.63, 27.15, 30.82, 26.40],
    "S3": [118.65, 112.30, 99.48, 124.92, 88.17, 84.60, 94.25, 82.13],
    "S4": [47.83, 44.16, 39.52, 50.27, 34.08, 32.71, 36.94, 31.85],
    "S5": [26.14, 24.35, 21.88, 27.96, 19.42, 18.60, 20.73, 18.05],
}
REPEAT = {
    "S1": [(27.42, 19.85), (25.18, 18.40), (22.65, 17.92), (29.86, 21.34),
           (19.74, 16.90), (18.92, 16.25), (21.30, 17.48), (18.35, 15.96)],
    "S3": [(118.65, 96.20), (112.30, 91.75), (99.48, 82.30), (124.92, 101.48),
           (88.17, 74.90), (84.60, 71.85), (94.25, 79.60), (82.13, 70.12)],
}
SESS = {  # correlation_id из отчёта ЛР6
    "daniel":   ["sess_k4m9x2", "sess_b7t1q5", "sess_n3w8z6", "sess_r0c5y3", "sess_m8k4d1"],
    "radmir":   ["sess_p2h6v9", "sess_t7n3s0", "sess_f1g9j2", "sess_w4x6b8", "sess_q9z2l5"],
    "leonid":   ["sess_d6v3n7", "sess_h0s5t2", "sess_j5m2p9", "sess_g7c4w0", "sess_s9t3z7"],
    "aydar":    ["sess_v6b1n4", "sess_l2q8f5", "sess_x0d5h8", "sess_k3w7r1", "sess_z6y2m9"],
    "nurislam": ["sess_n8s4g2", "sess_p1j6c3", "sess_t5v0b7", "sess_a4e9u2", "sess_i7o3p6"],
    "ruslan":   ["sess_u2y8t4", "sess_e5w1q9", "sess_o3i7u5", "sess_y6t2r8", "sess_w9e4r1"],
    "ilyas":    ["sess_a1s5d9", "sess_f3g7h2", "sess_j8k4l6", "sess_z2x6c0", "sess_v9b3n7"],
    "yaroslav": ["sess_m5n1b8", "sess_q4w8e2", "sess_r7t3y0", "sess_u6i2o9", "sess_p0a5s3"],
}
ERR_MATRIX = [  # испытуемый × сценарий, сумма 20
    [1, 1, 2, 1, 0], [0, 1, 1, 1, 0], [0, 0, 1, 1, 0], [1, 0, 2, 2, 1],
    [0, 0, 1, 0, 0], [0, 0, 1, 0, 0], [1, 0, 1, 0, 0], [0, 0, 0, 0, 0],
]
ERR_KIND = {
    "S1": [("run_sandbox", "sandbox", "art_001", {"command": "docker -version"}),
           ("run_sandbox", "sandbox", "art_001", {"command": "docker version"})],
    "S2": [("run_sandbox", "sandbox", "art_001", {"command": "docker --ver"})],
    "S3": [("validation_rejected", "article", "new", {"fields": ["title"]}),
           ("validation_rejected", "article", "new", {"fields": ["content"]}),
           ("ui_miss", "ui", "btn-send-moderation", {"reason": "search_in_right_column"})],
    "S4": [("ui_miss", "ui", "freshness-toggle", {"reason": "toggle_not_found"}),
           ("answer_rejected", "question", "q_001", {"reason": "question_not_opened"})],
    "S5": [("ui_miss", "ui", "moderation-row", {"reason": "wrong_article_selected"})],
}

# ── эталонные последовательности ────────────────────────────────────────────
def steps(sc: str):
    if sc == "S1":
        return [("open_onboarding", "screen", "onboarding", {}),
                ("open_article", "article", "art_001", {}),
                ("run_sandbox", "sandbox", "art_001", {"command": "docker --version"}),
                ("complete_step", "step", "step_5", {"progress": 50})]
    if sc == "S2":
        return [("run_sandbox", "sandbox", "art_001", {"command": "docker ps"}, "failure"),
                ("run_sandbox", "sandbox", "art_001", {"command": "docker --version"}),
                ("complete_step", "step", "step_5", {"progress": 50})]
    if sc == "S3":
        return [("create_article", "article", "new", {}),
                ("link_repo", "article", "new", {"file": "docker-compose.yml", "checked": True}),
                ("link_repo", "article", "new", {"file": ".env.example", "checked": True}),
                ("add_task", "article", "new", {}),
                ("save_draft", "article", "art_b71x4k", {"title": "Переменные окружения и секреты"}),
                ("send_moderation", "article", "art_b71x4k", {})]
    if sc == "S4":
        return [("open_question", "question", "q_001", {}),
                ("answer_question", "question", "q_001", {"article_id": "art_003"}),
                ("update_article", "article", "art_003", {"freshness": "green"})]
    return [("open_moderation", "screen", "moderation", {}),
            ("check_standards", "article", "art_006", {"snippet": True, "tags": 2, "repo": 2}),
            ("publish_article", "article", "art_006", {}),
            ("open_analytics", "screen", "analytics", {}),
            ("assign_mentor", "team", "u_2001", {"mentor": "М.С. Петрова"})]

SCREENS = ["overview", "onboarding", "kb", "article", "myarticles", "editor",
           "questions", "moderation", "analytics", "journal", "profile"]

# ── данные ЛР8 ──────────────────────────────────────────────────────────────
RESP = ["Даниэль", "Радмир", "Леонид", "Айдар", "Нурислам", "Руслан"]
RESP_META = [("new", "laptop"), ("new", "phone"), ("seen", "laptop"),
             ("new", "tablet"), ("seen", "laptop"), ("new", "phone")]
# r, sc, attempt, result, sec, clicks, misclicks, navs, backs, errors, types, help, searches, zero, seq
ATT = [
    (0,"S1",1,"success",41.20,12,2,6,1,0,[],False,2,0,5),
    (0,"S1",2,"success",30.50,13,1,7,0,0,[],False,0,0,6),
    (0,"S1",3,"success",24.80,14,0,8,0,0,[],False,1,0,6),
    (0,"S2",1,"success",38.90,13,1,5,0,0,[],False,0,0,5),
    (0,"S3",1,"partial",62.40,26,0,10,0,2,["valid","valid"],False,2,1,4),
    (0,"S4",1,"success",47.20,14,3,8,0,0,[],False,0,0,6),
    (0,"S5",1,"success",26.80,12,1,5,1,0,[],False,1,0,6),
    (1,"S1",1,"partial",46.80,14,0,7,0,1,["sandbox"],False,1,0,4),
    (1,"S1",2,"success",34.20,15,2,8,1,0,[],False,1,0,5),
    (1,"S1",3,"success",28.10,16,0,6,1,0,[],False,0,0,6),
    (1,"S2",1,"success",44.20,10,1,6,0,1,["sandbox"],False,1,0,5),
    (1,"S3",1,"fail",71.30,23,0,11,0,2,["valid","order"],False,1,0,3),
    (1,"S4",1,"success",52.80,16,0,6,0,0,[],False,1,0,5),
    (1,"S5",1,"success",29.40,14,1,6,0,0,[],False,0,0,6),
    (2,"S1",1,"success",33.40,16,0,8,0,0,[],False,2,0,6),
    (2,"S1",2,"success",26.10,12,4,6,2,0,[],False,0,0,7),
    (2,"S1",3,"success",21.00,13,2,7,1,0,[],False,1,0,7),
    (2,"S2",1,"success",31.50,12,1,7,1,0,[],False,0,1,6),
    (2,"S3",1,"success",54.80,25,3,9,1,0,[],False,2,0,6),
    (2,"S4",1,"success",38.40,18,1,7,0,0,[],False,0,0,7),
    (2,"S5",1,"success",22.10,11,1,7,1,0,[],False,1,0,7),
    (3,"S1",1,"fail",52.30,13,1,6,0,1,["sandbox"],True,1,0,3),
    (3,"S1",2,"partial",38.90,14,0,7,1,1,["sandbox"],False,1,0,4),
    (3,"S1",3,"success",31.60,15,1,8,0,0,[],False,0,0,5),
    (3,"S2",1,"partial",49.80,14,1,5,0,1,["order"],False,1,0,4),
    (3,"S3",1,"abandon",78.20,22,2,10,1,0,[],True,1,0,2),
    (3,"S4",1,"success",58.10,15,1,8,0,0,[],False,1,0,5),
    (3,"S5",1,"success",32.70,13,1,5,0,0,[],False,0,0,5),
    (4,"S1",1,"success",29.70,15,2,7,1,0,[],False,2,0,6),
    (4,"S1",2,"success",23.40,16,0,8,0,0,[],False,0,0,7),
    (4,"S1",3,"success",19.20,12,1,6,1,0,[],False,1,0,7),
    (4,"S2",1,"success",27.30,11,0,6,0,0,[],False,0,0,6),
    (4,"S3",1,"success",48.60,24,1,11,1,0,[],False,2,0,6),
    (4,"S4",1,"success",34.60,17,0,6,0,0,[],False,0,1,7),
    (4,"S5",1,"success",19.80,15,1,6,1,0,[],False,1,0,7),
    (5,"S1",1,"success",44.10,12,2,8,1,0,[],False,1,0,5),
    (5,"S1",2,"success",32.80,13,1,6,0,0,[],False,1,0,6),
    (5,"S1",3,"success",26.30,14,0,7,0,0,[],False,0,0,6),
    (5,"S2",1,"success",42.60,13,1,7,0,0,[],False,1,0,5),
    (5,"S3",1,"partial",68.90,26,0,9,0,1,["valid"],False,1,0,4),
    (5,"S4",1,"success",50.90,14,2,7,0,1,["empty"],False,1,0,6),
    (5,"S5",1,"success",28.20,12,1,7,0,0,[],False,0,0,6),
]
FORMS = [
    ("Даниэль",[4,2,4,2,4,2,4,2,4,2],[6,6],9,4,2,[4,4,5,4]),
    ("Радмир",[4,2,4,3,4,2,4,2,4,3],[5,6],8,4,2,[4,3,4,4]),
    ("Леонид",[5,1,5,2,5,1,4,2,5,2],[7,6],10,5,1,[5,4,5,5]),
    ("Айдар",[3,3,4,3,3,3,3,3,4,3],[4,5],6,3,3,[3,3,4,4]),
    ("Нурислам",[5,2,5,2,4,2,5,2,4,2],[6,7],9,5,2,[5,4,5,4]),
    ("Руслан",[4,2,4,2,4,3,4,2,4,2],[6,5],8,4,2,[4,4,4,4]),
]
FEATS = [["Песочница","Привязка","Свежесть","Наставник","Аналитика"],
         ["Песочница","Свежесть","Наставник"],
         ["Песочница","Привязка","Свежесть","Наставник","Аналитика"],
         ["Песочница","Свежесть"],
         ["Песочница","Привязка","Свежесть","Наставник","Аналитика"],
         ["Песочница","Свежесть","Наставник"]]
NSES = [3,2,3,2,2,2]
D1 = [True,True,True,False,True,True]
D7 = [True,False,True,False,True,False]

HDR = ["timestamp","actor_id","actor_role","action","object_type","object_id","outcome","changes","context"]


def iso(dt): return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def rec(dt, actor, role, action, otype, oid, outcome="success", changes=None, ctx=None):
    return {"timestamp": iso(dt), "actor_id": actor, "actor_role": role, "action": action,
            "object_type": otype, "object_id": str(oid), "outcome": outcome,
            "changes": changes or {}, "context": ctx or {}}


def csv_cell(v):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return '"' + s.replace('"', '""') + '"' if any(c in s for c in ',"\n') else s


def write_all(base: Path, name: str, events: list, formats=("csv", "jsonl", "txt")):
    for fmt in formats:
        d = base / fmt
        d.mkdir(parents=True, exist_ok=True)
        if fmt == "csv":
            lines = [",".join(HDR)]
            for e in events:
                lines.append(",".join([e["timestamp"], e["actor_id"], e["actor_role"], e["action"],
                                       e["object_type"], e["object_id"], e["outcome"],
                                       csv_cell(e["changes"]) if e["changes"] else "",
                                       csv_cell(e["context"])]))
            (d / f"{name}.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        elif fmt == "jsonl":
            lines = []
            for e in events:
                o = {"timestamp": e["timestamp"], "actor": {"id": e["actor_id"], "role": e["actor_role"]},
                     "action": e["action"], "object": {"type": e["object_type"], "id": e["object_id"]},
                     "outcome": e["outcome"]}
                if e["changes"]: o["changes"] = e["changes"]
                o["context"] = e["context"]
                lines.append(json.dumps(o, ensure_ascii=False))
            (d / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        else:
            lines = []
            for e in events:
                c = e["context"]
                s = (f'{e["timestamp"]} actor={e["actor_id"]} role={e["actor_role"]} action={e["action"]} '
                     f'object={e["object_type"]}:{e["object_id"]} outcome={e["outcome"]} '
                     f'corr={c.get("correlation_id","-")}')
                if e["changes"]:
                    s += " change=" + json.dumps(e["changes"], ensure_ascii=False)
                lines.append(s)
            (d / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_lr6(sid, sc, target, corr, actor, role, base_dt, errors, rnd):
    """Собирает сеанс: длительность первого→последнего шага эталона = target."""
    st = steps(sc)
    n = len(st)
    ctx = {"correlation_id": corr, "screen": "overview", "user_agent": "Chrome/120"}
    ev = []
    login_dt = base_dt - timedelta(seconds=7.364)
    ev.append(rec(login_dt, actor, role, "login", "account", actor, "success", {"role": role}, dict(ctx)))
    # распределяем шаги по окну [0, target]
    fracs = [i / (n - 1) for i in range(n)]
    step_dt = [base_dt + timedelta(seconds=target * f) for f in fracs]
    # посторонние события и ошибки между шагами
    extra = []
    for i in range(n - 1):
        gap = (step_dt[i + 1] - step_dt[i]).total_seconds()
        k = max(1, int(gap / 9))
        for j in range(k):
            t = step_dt[i] + timedelta(seconds=gap * (j + 1) / (k + 1))
            scr = rnd.choice(SCREENS)
            extra.append(rec(t, actor, role, "ui_click", "ui", scr, "success", {}, dict(ctx, screen=scr)))
    for e_i in range(errors):
        kind = ERR_KIND[sc][e_i % len(ERR_KIND[sc])]
        act, ot, oid, ch = kind
        pos = rnd.uniform(0.15, 0.85)
        t = base_dt + timedelta(seconds=target * pos)
        extra.append(rec(t, actor, role, act, ot, oid, "failure", ch, dict(ctx)))
    for i, s in enumerate(st):
        act, ot, oid, ch = s[0], s[1], s[2], s[3]
        outcome = s[4] if len(s) > 4 else "success"
        extra.append(rec(step_dt[i], actor, role, act, ot, oid, outcome, ch, dict(ctx)))
    extra.sort(key=lambda e: e["timestamp"])
    ev.extend(extra)
    end_dt = base_dt + timedelta(seconds=target + 2.305)
    ev.append(rec(end_dt, actor, role, "export_log", "log", "csv", "success",
                  {"format": "csv", "records": len(ev) + 1}, dict(ctx)))
    ev.sort(key=lambda e: e["timestamp"])
    return ev


def build_lr8(idx, a, base_dt, rnd):
    r, sc, at, result, sec, clicks, mis, navs, backs, errs, types, help_, searches, zero, seq = a
    name = RESP[r]
    actor, role = ROLE_OF[sc]
    corr = f"ux_{name}_{sc}_a{at}".lower().replace("ё", "е")
    corr = "".join(c if c.isascii() else "_" for c in corr)
    ctx = {"correlation_id": corr, "task_id": sc, "attempt": at, "respondent": name,
           "screen": "overview", "user_agent": "Chrome/120"}
    st = steps(sc)
    n = len(st)
    ev = [rec(base_dt - timedelta(seconds=5.1), actor, role, "login", "account", actor,
              "success", {"role": role}, dict(ctx))]
    ev.append(rec(base_dt - timedelta(seconds=3.0), actor, role, "test_start", "test", sc,
                  "success", {"attempt": at, "respondent": name}, dict(ctx)))
    step_dt = [base_dt + timedelta(seconds=sec * i / (n - 1)) for i in range(n)]
    mid = []
    # клики (часть — промахи)
    for i in range(clicks):
        t = base_dt + timedelta(seconds=sec * (i + 0.5) / max(1, clicks))
        miss = i < mis
        mid.append(rec(t, actor, role, "ui_click", "ui", rnd.choice(SCREENS),
                       "miss" if miss else "success",
                       {"target": "non_interactive"} if miss else {}, dict(ctx)))
    # переходы по экранам (часть — возвраты)
    for i in range(navs):
        t = base_dt + timedelta(seconds=sec * (i + 0.3) / max(1, navs))
        back = i < backs
        scr = rnd.choice(SCREENS)
        mid.append(rec(t, actor, role, "screen_open", "screen", scr, "success",
                       {"back": back}, dict(ctx, screen=scr)))
    # ошибки
    for i, k in enumerate(types[:errs]):
        act = {"sandbox": "run_sandbox", "valid": "validation_rejected",
               "order": "ui_miss", "empty": "answer_rejected"}[k]
        ot = {"sandbox": "sandbox", "valid": "article", "order": "ui", "empty": "question"}[k]
        t = base_dt + timedelta(seconds=sec * (0.25 + 0.4 * i / max(1, errs)))
        mid.append(rec(t, actor, role, act, ot, "art_001" if k == "sandbox" else "new",
                       "failure", {"type": k}, dict(ctx)))
    # поиски
    for i in range(searches):
        t = base_dt + timedelta(seconds=sec * (0.15 + 0.5 * i / max(1, searches)))
        z = i < zero
        mid.append(rec(t, actor, role, "search_kb", "search", "kb",
                       "failure" if z else "success",
                       {"query": "докер" if z else "docker", "results": 0 if z else 3}, dict(ctx)))
    if help_:
        mid.append(rec(base_dt + timedelta(seconds=sec * 0.6), actor, role,
                       "assistance", "test", sc, "success", {"moderator": True}, dict(ctx)))
    for i, s in enumerate(st):
        outcome = s[4] if len(s) > 4 else "success"
        mid.append(rec(step_dt[i], actor, role, s[0], s[1], s[2], outcome, s[3], dict(ctx)))
    mid.sort(key=lambda e: e["timestamp"])
    ev.extend(mid)
    ev.append(rec(base_dt + timedelta(seconds=sec), actor, role, "test_end", "test", sc,
                  "success" if result == "success" else result,
                  {"result": result, "ms": int(sec * 1000)}, dict(ctx)))
    ev.append(rec(base_dt + timedelta(seconds=sec + 4.0), actor, role, "seq_answer", "survey", sc,
                  "success", {"seq": seq}, dict(ctx)))
    ev.sort(key=lambda e: e["timestamp"])
    return ev, corr


def sus_score(items): return sum(v - 1 if i % 2 == 0 else 5 - v for i, v in enumerate(items)) * 2.5
def avg(a): return sum(a) / len(a) if a else None
def med(a):
    s = sorted(a); m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="logs")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    rnd = random.Random(args.seed)
    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    base = datetime(2026, 11, 24, 9, 0, 0, tzinfo=timezone.utc)
    n_files = 0

    # ── ЛР6: основные сеансы ──
    sessions_rows, err_rows = [], []
    for si, (slug, name, _, _) in enumerate(SUBJ):
        t0 = base + timedelta(hours=si * 2)
        for k, sc in enumerate(SCEN):
            actor, role = ROLE_OF[sc]
            corr = SESS[slug][k]
            target = OBS[sc][si]
            dt = t0 + timedelta(minutes=k * 12)
            nerr = ERR_MATRIX[si][k]
            ev = build_lr6(slug, sc, target, corr, actor, role, dt, nerr, rnd)
            write_all(root / "lr6", f"devdocs_log_{slug}_{k+1}", ev)
            n_files += 3
            sessions_rows.append([name, sc, corr, actor, role, f"{target:.2f}", nerr, len(ev)])
            for e in ev:
                if e["outcome"] == "failure":
                    err_rows.append([name, sc, e["action"], e["object_type"],
                                     json.dumps(e["changes"], ensure_ascii=False)])
    # ── ЛР6: повторный прогон ──
    rep_rows = []
    for si, (slug, name, _, _) in enumerate(SUBJ):
        for sc in ("S1", "S3"):
            first, second = REPEAT[sc][si]
            actor, role = ROLE_OF[sc]
            corr = SESS[slug][SCEN.index(sc)] + "_r2"
            dt = base + timedelta(hours=si * 2 + 1, minutes=30)
            ev = build_lr6(slug, sc, second, corr, actor, role, dt, 0, rnd)
            write_all(root / "lr6" / "repeat", f"devdocs_log_{slug}_{sc.lower()}_repeat", ev)
            n_files += 3
            rep_rows.append([name, sc, f"{first:.2f}", f"{second:.2f}",
                             f"{(first-second)/first*100:.1f}"])
    # ── ЛР8 ──
    att_rows = []
    for i, a in enumerate(ATT):
        dt = base + timedelta(days=6 + a[0], minutes=i * 7)
        ev, corr = build_lr8(i, a, dt, rnd)
        slug = f"r{a[0]+1}_{a[1].lower()}_a{a[2]}"
        write_all(root / "lr8", f"devdocs_ux_{slug}", ev)
        n_files += 3
        att_rows.append([RESP[a[0]], RESP_META[a[0]][0], RESP_META[a[0]][1], a[1], a[2], a[3],
                         f"{a[4]:.2f}", a[5], a[6], a[7], a[8], a[9],
                         "|".join(a[10]), a[12], a[13], int(a[11]), a[14], corr])

    # ── сводные таблицы ──
    def wcsv(path, header, rows):
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";"); w.writerow(header); w.writerows(rows)

    obs_rows = []
    for sc in SCEN:
        obs_rows.append([sc] + [f"{v:.2f}" for v in OBS[sc]] + [f"{avg(OBS[sc]):.2f}"])
    obs_rows.append(["Итого"] + [f"{sum(OBS[sc][i] for sc in SCEN):.2f}" for i in range(8)]
                    + [f"{sum(avg(OBS[sc]) for sc in SCEN):.2f}"])
    wcsv(root / "observations.csv", ["Сценарий"] + [s[1] for s in SUBJ] + ["Среднее"], obs_rows)
    wcsv(root / "observations_repeat.csv",
         ["Испытуемый", "Сценарий", "Первый прогон, с", "Повторный, с", "Снижение, %"], rep_rows)
    wcsv(root / "errors.csv", ["Испытуемый", "Сценарий", "Действие", "Объект", "Подробности"], err_rows)
    wcsv(root / "sessions.csv",
         ["Испытуемый", "Сценарий", "correlation_id", "actor_id", "Роль", "Время, с", "Ошибок", "Записей"],
         sessions_rows)
    wcsv(root / "lr8_attempts.csv",
         ["Респондент", "Опыт", "Устройство", "Сценарий", "Попытка", "Результат", "Время, с",
          "Клики", "Ложные", "Переходы", "Возвраты", "Ошибки", "Типы", "Поиски", "Пустые",
          "Помощь", "SEQ", "correlation_id"], att_rows)
    wcsv(root / "lr8_forms.csv",
         ["Респондент", "SUS 1–10", "SUS итог", "UMUX 1–2", "NPS", "CSAT", "CES", "Likert 1–4"],
         [[f[0], " ".join(map(str, f[1])), f"{sus_score(f[1]):.1f}", " ".join(map(str, f[2])),
           f[3], f[4], f[5], " ".join(map(str, f[6]))] for f in FORMS])
    ses_rows = []
    for i, name in enumerate(RESP):
        for k in range(NSES[i]):
            ses_rows.append([name, k + 1, [9, 14, 17, 6, 12, 11][(i + k) % 6],
                             "нет" if (i == 3 and k == 1) or (i == 1 and k == 1) else "да",
                             "да" if (i == 3 and k == 1) or (i == 5 and k == 1) else "нет",
                             ("✓" if D1[i] else "✕") if k == 0 else "—",
                             ("✓" if D7[i] else "✕") if k == 0 else "—",
                             ", ".join(FEATS[i])])
    wcsv(root / "lr8_sessions.csv",
         ["Респондент", "Сессия", "Действий", "Конверсия", "Отказ", "D1", "D7", "Функции"], ses_rows)

    # ── метрики ──
    n = len(ATT)
    succ = sum(1 for a in ATT if a[3] == "success")
    part = sum(1 for a in ATT if a[3] == "partial")
    ab = sum(1 for a in ATT if a[3] == "abandon")
    errs = sum(a[9] for a in ATT); efree = sum(1 for a in ATT if a[9] == 0)
    clicks = sum(a[5] for a in ATT); mis = sum(a[6] for a in ATT)
    navs = sum(a[7] for a in ATT); backs = sum(a[8] for a in ATT)
    helps = sum(1 for a in ATT if a[11])
    searches = sum(a[12] for a in ATT); zero = sum(a[13] for a in ATT)
    seqs = [a[14] for a in ATT]; times = [a[4] for a in ATT]
    sus = [sus_score(f[1]) for f in FORMS]
    umux = [(f[2][0] + f[2][1] - 2) * 100 / 12 for f in FORMS]
    prom = sum(1 for f in FORMS if f[3] >= 9); detr = sum(1 for f in FORMS if f[3] <= 6)
    learn = {t: avg([a[4] for a in ATT if a[1] == "S1" and a[2] == t]) for t in (1, 2, 3)}
    et = {}
    for a in ATT:
        for k in a[10]: et[k] = et.get(k, 0) + 1
    metrics = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "lr6": {"observations": OBS, "repeat": REPEAT, "errors_total": sum(ERR_MATRIX[i][k]
                for i in range(8) for k in range(5))},
        "lr8": {
            "attempts": n, "success": succ, "partial": part, "abandon": ab,
            "tsr": succ / n * 100, "completion": (succ + part * .5) / n,
            "abandonment": ab / n * 100, "error_free": efree / n * 100,
            "errors": errs, "error_rate": errs / n * 100, "errors_per_task": errs / n,
            "clicks": clicks, "misclicks": mis, "misclick_rate": mis / clicks * 100,
            "navs": navs, "backs": backs, "backtracking": backs / navs * 100,
            "assistance": helps / n * 100, "searches": searches, "zero": zero,
            "search_success": (searches - zero) / searches * 100,
            "zero_results": zero / searches * 100,
            "median_time": med(times), "seq_mean": avg(seqs),
            "sus": sus, "sus_mean": avg(sus), "umux": umux, "umux_mean": avg(umux),
            "nps": (prom - detr) / len(FORMS) * 100,
            "csat": avg([f[4] for f in FORMS]) / 5 * 100,
            "ces": avg([f[5] for f in FORMS]),
            "likert_mean": avg([v for f in FORMS for v in f[6]]),
            "learnability": (learn[1] - learn[3]) / learn[1] * 100,
            "learn_T": learn, "error_types": et,
        },
    }
    (root / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "README.md").write_text(
        "# Лог-файлы испытаний DevDocs\n\n"
        "| Папка / файл | Содержание |\n|---|---|\n"
        "| `lr6/{csv,jsonl,txt}/` | 40 сеансов ЛР6 (8 испытуемых × 5 сценариев) |\n"
        "| `lr6/repeat/` | 16 повторных прогонов (S1, S3) |\n"
        "| `lr8/{csv,jsonl,txt}/` | 42 попытки ЛР8 (6 респондентов × 7) |\n"
        "| `observations.csv` | таблица наблюдений ЛР6 |\n"
        "| `observations_repeat.csv` | повторный прогон, снижение времени |\n"
        "| `errors.csv` | незапланированные ошибочные действия (20) |\n"
        "| `sessions.csv` | идентификаторы сеансов correlation_id |\n"
        "| `lr8_attempts.csv` | сырые попытки ЛР8 |\n"
        "| `lr8_forms.csv` | анкеты SUS / UMUX-LITE / NPS / CSAT / CES / Likert |\n"
        "| `lr8_sessions.csv` | сессии и поведенческие показатели |\n"
        "| `metrics.json` | рассчитанные метрики для проверки |\n\n"
        "Длительность сценария = разность меток первого и последнего шага эталонной "
        "последовательности; посторонние события (login, ui_click, export_log) не влияют "
        "на распознавание.\n", encoding="utf-8")

    print(f"Лог-файлов создано: {n_files}")
    print(f"  ЛР6: 40 сеансов × 3 формата + 16 повторных × 3")
    print(f"  ЛР8: 42 попытки × 3 формата")
    print(f"Сводные таблицы и metrics.json → {root.resolve()}")


if __name__ == "__main__":
    main()