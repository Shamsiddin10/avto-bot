import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN topilmadi! .env faylini tekshiring.")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Savatni saqlash uchun lug'at (Foydalanuvchi ID -> Tovar ro'yxati)
carts = {}

# --------- KLAVIATURALAR (TUGMALAR) ---------

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🚗 Mashina modellari")],
        [KeyboardButton(text="🛒 Savat"), KeyboardButton(text="📞 Biz bilan aloqa")]
    ],
    resize_keyboard=True
)

models_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🚙 Chevrolet"), KeyboardButton(text="🚘 Lada"), KeyboardButton(text="🚖 Hyundai")],
        [KeyboardButton(text="🏎 Kia"), KeyboardButton(text="🚙 Toyota"), KeyboardButton(text="🚘 Mercedes")],
        [KeyboardButton(text="🚖 BMW"), KeyboardButton(text="🔙 Asosiy menyu")]
    ],
    resize_keyboard=True
)

order_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🛍 Buyurtma berish", callback_data="make_order")],
        [InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="clear_cart")]
    ]
)

# --------- MAHSULOTLAR BAZASI ---------
products = {
    "Chevrolet": [
        {"id": "c1", "name": "Motor moyi (Castrol)", "price": 350000, "img": "https://placehold.co/600x400/292929/ffffff?text=Motor+Moyi\n(Chevrolet)"},
        {"id": "c2", "name": "Tormoz kalodkasi (Gentra)", "price": 150000, "img": "https://placehold.co/600x400/292929/ffffff?text=Tormoz+Kalodkasi"},
        {"id": "c3", "name": "Akkumulyator (Delkor)", "price": 800000, "img": "https://placehold.co/600x400/292929/ffffff?text=Akkumulyator"}
    ],
    "Lada": [
        {"id": "l1", "name": "Fara (Lada Vesta)", "price": 1200000, "img": "https://placehold.co/600x400/292929/ffffff?text=Lada+Fara"},
        {"id": "l2", "name": "Svecha (Lada)", "price": 100000, "img": "https://placehold.co/600x400/292929/ffffff?text=Lada+Svecha"}
    ],
    "Hyundai": [
        {"id": "h1", "name": "Havo filtri (Sonata)", "price": 80000, "img": "https://placehold.co/600x400/292929/ffffff?text=Havo+Filtri\n(Hyundai)"},
        {"id": "h2", "name": "Moy filtri (Elantra)", "price": 60000, "img": "https://placehold.co/600x400/292929/ffffff?text=Moy+Filtri\n(Hyundai)"}
    ],
    "Kia": [
        {"id": "k1", "name": "Amortizator (K5)", "price": 450000, "img": "https://placehold.co/600x400/292929/ffffff?text=Amortizator\n(Kia)"},
        {"id": "k2", "name": "Rul tyagasi (Optima)", "price": 200000, "img": "https://placehold.co/600x400/292929/ffffff?text=Rul+Tyagasi"}
    ],
    "Toyota": [
        {"id": "t1", "name": "Kalonka (Camry)", "price": 400000, "img": "https://placehold.co/600x400/292929/ffffff?text=Kalonka\n(Toyota)"},
        {"id": "t2", "name": "Moy filtri (Prado)", "price": 120000, "img": "https://placehold.co/600x400/292929/ffffff?text=Moy+Filtri\n(Toyota)"}
    ],
    "Mercedes": [
        {"id": "m1", "name": "Fara (W212)", "price": 3000000, "img": "https://placehold.co/600x400/292929/ffffff?text=Fara\n(Mercedes)"},
        {"id": "m2", "name": "Bambuk (W222)", "price": 1500000, "img": "https://placehold.co/600x400/292929/ffffff?text=Bambuk\n(Mercedes)"}
    ],
    "BMW": [
        {"id": "b1", "name": "Radiator (X5)", "price": 2500000, "img": "https://placehold.co/600x400/292929/ffffff?text=Radiator\n(BMW)"},
        {"id": "b2", "name": "Tormoz diski (M5)", "price": 1800000, "img": "https://placehold.co/600x400/292929/ffffff?text=Tormoz+Diski\n(BMW)"}
    ]
}

# Mahsulotlarni ID orqali qidirish uchun
all_products = {}
for brand_items in products.values():
    for item in brand_items:
        all_products[item["id"]] = item

# --------- HANDLERLAR (BUYRUQLAR) ---------

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}!\n\n"
        f"🇺🇿 O'zbekiston Avto Ehtiyot Qismlari do'koniga xush kelibsiz.",
        reply_markup=main_menu
    )

@dp.message(F.text == "🔙 Asosiy menyu")
async def back_to_main(message: Message):
    await message.answer("Asosiy menyudasiz. Nimani tanlaysiz?", reply_markup=main_menu)

@dp.message(F.text == "🚗 Mashina modellari")
async def show_models(message: Message):
    await message.answer("Qaysi mashina uchun ehtiyot qism qidiryapsiz?", reply_markup=models_menu)

# Mashina rusumi tanlanganda rasmlar bilan chiqarish
@dp.message(F.text.in_({"🚙 Chevrolet", "🚘 Lada", "🚖 Hyundai", "🏎 Kia", "🚙 Toyota", "🚘 Mercedes", "🚖 BMW"}))
async def show_brand_products(message: Message):
    brand = message.text.split(" ")[1] # "🚙 Chevrolet" matnidan "Chevrolet" so'zini ajratib oladi
    
    if brand not in products or not products[brand]:
        await message.answer(f"{brand} uchun hozircha tovarlar yo'q.", reply_markup=models_menu)
        return
        
    await message.answer(f"✅ {brand} uchun ehtiyot qismlar:")
    
    # Har bir mahsulotni rasmi bilan alohida xabar qilib jo'natamiz
    for item in products[brand]:
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"🛒 Savatga qo'shish", callback_data=f"add_{item['id']}")]
        ])
        caption_text = f"📦 <b>{item['name']}</b>\n💰 Narxi: {item['price']} UZS"
        
        try:
            await message.answer_photo(
                photo=item["img"],
                caption=caption_text,
                parse_mode="HTML",
                reply_markup=markup
            )
        except Exception as e:
            # Agar Telegram rasmni internetdan yuklay olmasa, faqat matn o'zini jo'natamiz
            await message.answer(
                text=f"🖼 <i>(Rasm yuklanmadi)</i>\n\n{caption_text}",
                parse_mode="HTML",
                reply_markup=markup
            )

# Savatga qo'shish tugmasi (Inline) bosilganda
@dp.callback_query(F.data.startswith("add_"))
async def process_add_to_cart(callback: CallbackQuery):
    product_id = callback.data.split("_")[1]
    product = all_products.get(product_id)
    
    if product:
        user_id = callback.from_user.id
        if user_id not in carts:
            carts[user_id] = []
        carts[user_id].append(product)
        
        # Ekrandagi xabar tepadagi bildirishnoma (alert) ko'rinishida chiqadi
        await callback.answer(f"✅ {product['name']} savatga qo'shildi!", show_alert=True)
    else:
        await callback.answer("Xatolik! Tovar topilmadi.", show_alert=True)

# Savatni ko'rish
@dp.message(F.text == "🛒 Savat")
async def show_cart(message: Message):
    user_id = message.from_user.id
    user_cart = carts.get(user_id, [])
    
    if not user_cart:
        await message.answer("Sizning savatingiz hozircha bo'sh. Xaridni boshlash uchun mashina modellarini ko'ring.")
        return
        
    text = "<b>🛒 Sizning savatingizda:</b>\n\n"
    total_price = 0
    
    for i, item in enumerate(user_cart, 1):
        text += f"{i}. {item['name']} - {item['price']} UZS\n"
        total_price += item['price']
        
    text += f"\n💵 <b>Jami to'lov: {total_price} UZS</b>"
    
    # Savat ostida "Buyurtma berish" inline klaviaturasini chiqaramiz
    await message.answer(text, parse_mode="HTML", reply_markup=order_menu)

# Savatni tozalash tugmasi bosilganda
@dp.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id in carts:
        carts[user_id] = []
    
    await callback.message.edit_text("🗑 Savat tozalandi. Yangi xaridlarni boshlashingiz mumkin.")
    await callback.answer("Savat tozalandi")

# Buyurtma berish tugmasi bosilganda
@dp.callback_query(F.data == "make_order")
async def make_order(callback: CallbackQuery):
    user_id = callback.from_user.id
    user_cart = carts.get(user_id, [])
    
    if not user_cart:
        await callback.answer("Savatingiz bo'sh!", show_alert=True)
        return
        
    # Xarid muvaffaqiyatli bo'lsa, savat bo'shatiladi
    carts[user_id] = []
    
    await callback.message.edit_text(
        "🎉 <b>Buyurtmangiz muvaffaqiyatli qabul qilindi!</b>\n\n"
        "Tez orada operatorlarimiz siz bilan bog'lanishadi. Bizni tanlaganingiz uchun rahmat!",
        parse_mode="HTML"
    )
    await callback.answer()

@dp.message(F.text == "📞 Biz bilan aloqa")
async def contact_us(message: Message):
    await message.answer(
        "📍 Bizning manzil: Andijon shahri, Bog'ishamol ko'chasi, \n"
        "📞 Telefon: +998 93 105 01 16\n"
        "👨‍💻 Telegram admin: @shamsiddinddeveloper"
    )

@dp.message()
async def unknown_text(message: Message):
    await message.answer("Iltimos, pastdagi menyu tugmalaridan foydalaning 👇", reply_markup=main_menu)

# Render.com uchun soxta veb-server (Port xatosini oldini olish uchun)
async def handle_ping(request):
    return web.Response(text="Bot is running!")

async def start_dummy_server():
    app = web.Application()
    app.router.add_get('/', handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f"Web server port {port} da ishga tushdi")

async def main():
    print("Avto ehtiyot qismlar boti ishga tushdi...")
    # Veb-serverni ishga tushirish (Render uchun kerak)
    await start_dummy_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot to'xtatildi!")
