import logging
import random
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

# 🔑 Token va Admin ID
BOT_TOKEN = "8229947130:AAH9wGO65gQ-11ZurkqF11rLX-ylvBL5FZY"
ADMIN_ID = 7752032178

# Bot va Dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Logging
logging.basicConfig(level=logging.INFO)

# Ma'lumotlar
orders = {}            # buyurtmalar
users = set()          # foydalanuvchilar
channels = []          # majburiy kanallar

# FSM (holatlar)
class OrderForm(StatesGroup):
    waiting_for_info = State()

class AdminForm(StatesGroup):
    active = State()
    waiting_for_id = State()
    waiting_for_ads = State()
    waiting_for_channel_add = State()
    waiting_for_channel_remove = State()

# 📌 Foydalanuvchi start komandasi
@dp.message(CommandStart())
async def start_command(message: types.Message, state: FSMContext):
    users.add(message.from_user.id)  # foydalanuvchini qo‘shib qo‘yamiz

    # kanal tekshiruvi
    if channels:
        not_joined = []
        for ch in channels:
            try:
                member = await bot.get_chat_member(ch, message.from_user.id)
                if member.status == "left":
                    not_joined.append(ch)
            except:
                not_joined.append(ch)

        if not_joined:
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔗 Kanalga o‘tish", url=f"https://t.me/{ch.replace('@','')}")]
                    for ch in not_joined
                ]
            )
            await message.answer("❌ Botdan foydalanish uchun quyidagi kanallarga a’zo bo‘ling qayta start bosing /start:", reply_markup=kb)
            return

    text = (
        f"👋 Assalomu alaykum, <b>{message.from_user.first_name}</b>!\n\n"
        "🤖 LogoPush botga xush kelibsiz!\n\n"
        "📌 Logo Yoki Avatar Yartish uchhun Aniq malumot yoizng rang qande bolshi va nimalr bolshni\n"
        "Masalan:\n➡️ LOgo: orqa fon qora matin rangi gold anq malumot yozing\n➡️ Avatar anime korinshda KIyim qozil \n➡️ Pubg logo nomi 'Dev Spacee'\n\n"
        "✍️ Iltimos, logo avatar uchun anq malumot kiritng:"
    )
    await message.answer(text, parse_mode="HTML")
    await state.set_state(OrderForm.waiting_for_info)

# 📩 Buyurtma olish
@dp.message(OrderForm.waiting_for_info)
async def process_info(message: types.Message, state: FSMContext):
    order_id = random.randint(10000, 99999)
    orders[order_id] = message.from_user.id

    await message.answer(
        f"✅ Buyurtmangiz qabul qilindi!\n"
        f"🆔 Buyurtma ID: <b>{order_id}</b>\n"
        "⏳ Buyurtmangiz 30 Dqiqa ichda tayyor boldi.",
        parse_mode="HTML"
    )

    username = f"@{message.from_user.username}" if message.from_user.username else "❌ Username yo‘q"
    admin_text = (
        "📩 <b>Yangi buyurtma!</b>\n\n"
        f"👤 Foydalanuvchi: {message.from_user.first_name}\n"
        f"🆔 User ID: <code>{message.from_user.id}</code>\n"
        f"🔗 Username: {username}\n"
        f"📌 Buyurtma ID: <b>{order_id}</b>\n\n"
        f"📝 Matn:\n{message.text}"
    )

    await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    await state.clear()

# 📷 Admin logo yuboradi
@dp.message(AdminForm.active, F.photo)
async def receive_logo(message: types.Message, state: FSMContext):
    if message.from_user.id == ADMIN_ID:
        photo_id = message.photo[-1].file_id
        await state.update_data(photo_id=photo_id)

        if not orders:
            await message.answer("❌ Buyurtmalar yo‘q.")
            return

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=f"📌 ID: {oid}", callback_data=f"sendto:{oid}")]
                for oid in orders.keys()
            ]
        )
        await message.answer("📌 Qaysi buyurtmaga yuborilsin?", reply_markup=kb)
        await state.set_state(AdminForm.waiting_for_id)

# 📩 Logoni foydalanuvchiga yuborish
@dp.callback_query(F.data.startswith("sendto"))
async def send_logo(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id == ADMIN_ID:
        order_id = int(callback.data.split(":")[1])
        data = await state.get_data()
        photo_id = data.get("photo_id")

        if order_id in orders:
            user_id = orders[order_id]
            await bot.send_photo(
                chat_id=user_id,
                photo=photo_id,
                caption="📷 Sizning logotipingiz tayyor! ✅\n\nyana qayta buyurtma bermoqchi bolsez /start bosing! ✅"
            )
            await callback.message.answer(f"✅ Logo foydalanuvchiga yuborildi (ID: {order_id}).")
            del orders[order_id]
        else:
            await callback.message.answer("❌ Noto‘g‘ri ID tanlandi.")

        await state.set_state(AdminForm.active)

# ⚙️ Admin panel komandasi
@dp.message(F.text == "/admin")
async def admin_panel(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin:users")],
            [InlineKeyboardButton(text="📢 Reklama yuborish", callback_data="admin:ads")],
            [InlineKeyboardButton(text="➕ Kanal ulash", callback_data="admin:add_channel")],
            [InlineKeyboardButton(text="❌ Kanal uzish", callback_data="admin:remove_channel")],
        ]
    )
    await message.answer("⚙️ Admin panel:", reply_markup=kb)
    await state.set_state(AdminForm.active)

# 🔧 Admin tugmalar
@dp.callback_query(F.data.startswith("admin"))
async def handle_admin_panel(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return

    action = callback.data.split(":")[1]

    if action == "users":
        await callback.message.answer(f"👥 Foydalanuvchilar soni: <b>{len(users)}</b>", parse_mode="HTML")

    elif action == "ads":
        await callback.message.answer("📢 Reklama matnini yuboring:")
        await state.set_state(AdminForm.waiting_for_ads)

    elif action == "add_channel":
        await callback.message.answer("🔗 Kanal username yoki ID yuboring (masalan: @kanal):")
        await state.set_state(AdminForm.waiting_for_channel_add)

    elif action == "remove_channel":
        if not channels:
            await callback.message.answer("❌ Hech qanday kanal ulanmagan.")
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=ch, callback_data=f"removech:{ch}")]
                for ch in channels
            ]
        )
        await callback.message.answer("❌ Qaysi kanalni uzmoqchisiz?", reply_markup=kb)
        await state.set_state(AdminForm.waiting_for_channel_remove)

# 📢 Reklama yuborish
@dp.message(AdminForm.waiting_for_ads)
async def send_ads(message: types.Message, state: FSMContext):
    if message.from_user.id == ADMIN_ID:
        text = message.text
        for uid in users:
            try:
                await bot.send_message(uid, f"📢 Reklama:\n\n{text}")
            except:
                pass
        await message.answer("✅ Reklama barcha foydalanuvchilarga yuborildi.")
        await state.set_state(AdminForm.active)

# ➕ Kanal qo‘shish
@dp.message(AdminForm.waiting_for_channel_add)
async def add_channel(message: types.Message, state: FSMContext):
    ch = message.text.strip()
    if not ch.startswith("@"):
        await message.answer("❌ Iltimos, kanal username ni @ bilan yuboring.")
        return
    if ch not in channels:
        channels.append(ch)
        await message.answer(f"✅ Kanal qo‘shildi: {ch}")
    else:
        await message.answer("❌ Bu kanal allaqachon ulangan.")
    await state.set_state(AdminForm.active)

# ❌ Kanalni uzish
@dp.callback_query(F.data.startswith("removech"))
async def remove_channel(callback: types.CallbackQuery, state: FSMContext):
    ch = callback.data.split(":")[1]
    if ch in channels:
        channels.remove(ch)
        await callback.message.answer(f"✅ Kanal uzildi: {ch}")
    else:
        await callback.message.answer("❌ Kanal topilmadi.")
    await state.set_state(AdminForm.active)

# Run bot
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
