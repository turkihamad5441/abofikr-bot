import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

from database import (
    add_idea_and_points,
    add_violation,
    ban_user,
    edit_idea_text,
    get_banned_users,
    get_staff,
    get_targets,
    get_top_users,
    get_user_ideas,
    get_user_points,
    get_user_rank,
    get_violations,
    init_db,
    set_role,
    set_target,
    set_user_points,
    unban_user,
)


def is_owner_or_staff(user_id: int) -> bool:
    owner_id = os.getenv("OWNER_ID", "").strip()
    if owner_id and str(user_id) == owner_id:
        return True
    staff = get_staff()
    return any(str(s["user_id"]) == str(user_id) for s in staff)


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "حياك الله في بوت أبو فكرة (0.1.1)! 💡\n"
        "أوامر الأعضاء:\n"
        "• /فكرة [النص] — إضافة فكرة (+10 نقاط)\n"
        "• /فكرة_ونقاط [الفكرة] | [النقاط] — إضافة فكرة بنقاط محددة\n"
        "• /تعديل_فكرة [الرقم] [النص الجديد] — تعديل فكرتك\n"
        "• /افكاري — عرض آخر أفكارك\n"
        "• /نقاطي و /بطاقتي — رصيدك وترتيبك\n"
        "• /ترتيب و /سؤال — المتفاعلون وسؤال التفاعل\n\n"
        "أوامر الإدارة والمشرفين:\n"
        "• /ربط [channel|group] [chat_id] [الاسم]\n"
        "• /نشر [channel|group] [النص]\n"
        "• /مشرف [user_id] [الاسم] [admin|mod|member]\n"
        "• /المشرفون — عرض الإداريين والمشرفين\n"
        "• /مخالفة [user_id] [الاسم] | [السبب]\n"
        "• /المخالفون — عرض سجل المخالفات\n"
        "• /حظر [user_id] [الاسم] | [السبب] و /رفع_حظر [user_id]\n"
        "• /المحظورون — عرض قائمة المحظورين"
    )


async def idea_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    idea_text = " ".join(context.args).strip()
    if not idea_text:
        await update.message.reply_text("اكتب فكرتك بعد الأمر، مثل:\n/فكرة نسوي فعالية أسبوعية خفيفة")
        return

    user = update.effective_user
    name = user.first_name or "عضو"
    idea_id, new_points = add_idea_and_points(str(user.id), name, idea_text, points_reward=10)
    await update.message.reply_text(
        f"كفو يا {name}! تم حفظ فكرتك رقم #{idea_id} 💡\n"
        f"مجموع نقاطك الآن: {new_points} نقطة."
    )


async def idea_and_points_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    raw_text = " ".join(context.args).strip()
    if "|" not in raw_text:
        await update.message.reply_text("الاستخدام:\n/فكرة_ونقاط نسوي مسابقة أسبوعية | 15")
        return

    idea_part, points_part = [p.strip() for p in raw_text.split("|", 1)]
    if not idea_part:
        await update.message.reply_text("اكتب نص الفكرة قبل علامة |.")
        return
    try:
        pts = int(points_part)
    except ValueError:
        await update.message.reply_text("بعد علامة | اكتب رقمًا صحيحًا للنقاط.")
        return

    user = update.effective_user
    name = user.first_name or "عضو"
    idea_id, new_points = add_idea_and_points(str(user.id), name, idea_part, points_reward=pts)
    await update.message.reply_text(
        f"تم حفظ الفكرة رقم #{idea_id} وإضافة {pts} نقطة 💡\n"
        f"مجموع نقاطك الآن: {new_points} نقطة."
    )


async def edit_idea_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if len(context.args) < 2:
        await update.message.reply_text("الاستخدام:\n/تعديل_فكرة [رقم الفكرة] [النص الجديد]")
        return
    try:
        idea_num = int(context.args[0])
    except ValueError:
        await update.message.reply_text("رقم الفكرة لازم يكون رقمًا صحيحًا.")
        return

    new_text = " ".join(context.args[1:]).strip()
    if edit_idea_text(str(update.effective_user.id), idea_num, new_text):
        await update.message.reply_text(f"تم تعديل الفكرة رقم #{idea_num} بنجاح.")
    else:
        await update.message.reply_text("ما لقيت فكرة بهذا الرقم تابعة لحسابك.")


async def my_ideas_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    ideas = get_user_ideas(str(update.effective_user.id), limit=5)
    if not ideas:
        await update.message.reply_text("ما عندك أفكار مسجلة للحين.")
        return
    lines = ["💡 آخر أفكارك المسجلة:"] + [f"#{i['id']} — {i['idea']}" for i in ideas]
    await update.message.reply_text("\n".join(lines))


async def my_points_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    user = update.effective_user
    points = get_user_points(str(user.id))
    await update.message.reply_text(f"يا {user.first_name}، رصيدك الحالي هو: {points} نقطة.")


async def my_card_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    user = update.effective_user
    uid = str(user.id)
    points = get_user_points(uid)
    rank = get_user_rank(uid)
    rank_text = f"#{rank}" if rank else "غير مصنّف بعد"
    await update.message.reply_text(
        f"🪪 بطاقة العضو\n"
        f"• الاسم: {user.first_name or 'عضو'}\n"
        f"• النقاط: {points}\n"
        f"• الترتيب: {rank_text}"
    )


async def edit_points_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not context.args:
        await update.message.reply_text("الاستخدام:\n/تعديل_نقاط [العدد الجديد]")
        return
    try:
        new_pts = int(context.args[0])
    except ValueError:
        await update.message.reply_text("اكتب عددًا صحيحًا للنقاط.")
        return

    user = update.effective_user
    saved_pts = set_user_points(str(user.id), user.first_name or "عضو", new_pts)
    await update.message.reply_text(f"تم تحديث نقاطك إلى: {saved_pts} نقطة.")


async def leaderboard_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    top_users = get_top_users(limit=5)
    if not top_users:
        await update.message.reply_text("ما فيه نقاط مسجلة للحين.")
        return
    lines = ["🏆 قائمة أكثر الأعضاء تفاعلًا:"] + [
        f"{idx}. {m['name']} ({m['role']}) — {m['points']} نقطة"
        for idx, m in enumerate(top_users, start=1)
    ]
    await update.message.reply_text("\n".join(lines))


async def daily_question_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "🎯 سؤال التفاعل:\n"
        "وش فكرة فعالية خفيفة تحبون نسويها في المجموعة هالأسبوع؟ شاركونا بأمر /فكرة!"
    )


async def link_target_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة والمشرفين.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("الاستخدام:\n/ربط [channel|group] [chat_id] [اسم اختياري]")
        return

    key = context.args[0].lower()
    if key not in ("channel", "group"):
        await update.message.reply_text("النوع يجب أن يكون channel أو group.")
        return
    chat_id = context.args[1]
    title = " ".join(context.args[2:]).strip() or key
    set_target(key, chat_id, title)
    await update.message.reply_text(f"تم ربط {key}: {title} ({chat_id}).")


async def publish_target_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة والمشرفين.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("الاستخدام:\n/نشر [channel|group] [النص]")
        return

    key = context.args[0].lower()
    text = " ".join(context.args[1:]).strip()
    targets = {t["key"]: t for t in get_targets()}
    if key not in targets:
        await update.message.reply_text(f"ما فيه {key} مربوط للحين. استخدم /ربط أولًا.")
        return

    chat_id_raw = targets[key]["chat_id"]
    chat_id: int | str = int(chat_id_raw) if chat_id_raw.lstrip("-").isdigit() else chat_id_raw
    try:
        await context.bot.send_message(chat_id=chat_id, text=text)
        await update.message.reply_text("تم إرسال الرسالة بنجاح.")
    except Exception as exc:
        await update.message.reply_text(f"تعذّر الإرسال، تأكد من إضافة البوت وصلاحياته: {exc}")


async def set_staff_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة.")
        return
    if len(context.args) < 3:
        await update.message.reply_text("الاستخدام:\n/مشرف [user_id] [الاسم] [admin|mod|member]")
        return

    uid, name, role = context.args[0], context.args[1], context.args[2].lower()
    if role not in ("admin", "mod", "member"):
        await update.message.reply_text("الدور يجب أن يكون admin أو mod أو member.")
        return
    set_role(uid, name, role)
    await update.message.reply_text(f"تم تحديث دور {name} ({uid}) إلى: {role}.")


async def staff_list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    staff = get_staff()
    if not staff:
        await update.message.reply_text("لا يوجد إداريون أو مشرفون مسجلون في قاعدة البيانات بعد.")
        return
    lines = ["🛡️ الإداريون والمشرفون:"] + [
        f"• {s['name']} ({s['user_id']}) — الدور: {s['role']} | النقاط: {s['points']}"
        for s in staff
    ]
    await update.message.reply_text("\n".join(lines))


async def violation_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة والمشرفين.")
        return
    raw = " ".join(context.args).strip()
    if "|" not in raw:
        await update.message.reply_text("الاستخدام:\n/مخالفة [user_id] [الاسم] | [السبب]")
        return
    left, reason = [p.strip() for p in raw.split("|", 1)]
    parts = left.split(maxsplit=1)
    if len(parts) < 2 or not reason:
        await update.message.reply_text("اكتب المعرّف والاسم ثم | ثم السبب.")
        return

    uid, name = parts[0], parts[1]
    vid = add_violation(uid, name, reason, update.effective_user.first_name or str(update.effective_user.id))
    await update.message.reply_text(f"تم تسجيل مخالفة رقم #{vid} ضد {name} ({uid}).")


async def violations_list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    rows = get_violations(limit=10)
    if not rows:
        await update.message.reply_text("سجل المخالفات فارغ.")
        return
    lines = ["⚠️ سجل المخالفين:"] + [
        f"#{r['id']} — {r['target_name']} ({r['target_id']}): {r['reason']}"
        for r in rows
    ]
    await update.message.reply_text("\n".join(lines))


async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة والمشرفين.")
        return
    raw = " ".join(context.args).strip()
    if "|" not in raw:
        await update.message.reply_text("الاستخدام:\n/حظر [user_id] [الاسم] | [السبب]")
        return
    left, reason = [p.strip() for p in raw.split("|", 1)]
    parts = left.split(maxsplit=1)
    if len(parts) < 2 or not reason:
        await update.message.reply_text("اكتب المعرّف والاسم ثم | ثم السبب.")
        return

    uid, name = parts[0], parts[1]
    ban_user(uid, name, reason, update.effective_user.first_name or str(update.effective_user.id))
    await update.message.reply_text(f"تمت إضافة {name} ({uid}) إلى قائمة المحظورين.")


async def unban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if not is_owner_or_staff(update.effective_user.id):
        await update.message.reply_text("هذا الأمر مخصص للإدارة والمشرفين.")
        return
    if not context.args:
        await update.message.reply_text("الاستخدام:\n/رفع_حظر [user_id]")
        return
    if unban_user(context.args[0]):
        await update.message.reply_text("تمت إزالة المستخدم من قائمة المحظورين.")
    else:
        await update.message.reply_text("المستخدم غير موجود في قائمة المحظورين.")


async def banned_list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    rows = get_banned_users(limit=15)
    if not rows:
        await update.message.reply_text("قائمة المحظورين فارغة.")
        return
    lines = ["🚫 الأشخاص المحظورون:"] + [
        f"• {r['name']} ({r['user_id']}) — السبب: {r['reason']}"
        for r in rows
    ]
    await update.message.reply_text("\n".join(lines))


def main() -> None:
    token = os.getenv("9033194094:AAFraAcEL9J_oI0YyaxNBJxO9jrwa3hAIdo")
    if not token:
        raise RuntimeError("لم يتم العثور على متغير البيئة BOT_TOKEN.")

    init_db()
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("فكرة", idea_cmd))
    app.add_handler(CommandHandler("فكرة_ونقاط", idea_and_points_cmd))
    app.add_handler(CommandHandler("تعديل_فكرة", edit_idea_cmd))
    app.add_handler(CommandHandler("افكاري", my_ideas_cmd))
    app.add_handler(CommandHandler("نقاطي", my_points_cmd))
    app.add_handler(CommandHandler("بطاقتي", my_card_cmd))
    app.add_handler(CommandHandler("تعديل_نقاط", edit_points_cmd))
    app.add_handler(CommandHandler("ترتيب", leaderboard_cmd))
    app.add_handler(CommandHandler("سؤال", daily_question_cmd))
    app.add_handler(CommandHandler("ربط", link_target_cmd))
    app.add_handler(CommandHandler("نشر", publish_target_cmd))
    app.add_handler(CommandHandler("مشرف", set_staff_cmd))
    app.add_handler(CommandHandler("المشرفون", staff_list_cmd))
    app.add_handler(CommandHandler("مخالفة", violation_cmd))
    app.add_handler(CommandHandler("المخالفون", violations_list_cmd))
    app.add_handler(CommandHandler("حظر", ban_cmd))
    app.add_handler(CommandHandler("رفع_حظر", unban_cmd))
    app.add_handler(CommandHandler("المحظورون", banned_list_cmd))

    app.run_polling()


if __name__ == "__main__":
    main()
