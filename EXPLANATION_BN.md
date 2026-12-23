# প্রজেক্ট ব্যাখ্যা (সহজ বাংলায়)

## ১. এক লাইনে

"এটি Django REST Framework দিয়ে বানানো একটি E-commerce API। Admin category ও product যোগ করেন,
customer account খুলে cart-এ product রাখেন এবং order দেন।"

এখানে কোনো ওয়েবসাইটের ডিজাইন নেই। এটি শুধু backend: ডেটা নেয় ও JSON আকারে ফেরত দেয়।

## ২. চারটি app

| App | কাজ | Model |
|---|---|---|
| accounts | Registration, login | User |
| products | Category, product, ছবি | Category, Product, ProductImage |
| cart | Shopping cart | Cart, CartItem |
| orders | Order | Order, OrderItem |

আলাদা app রাখার কারণ: প্রতিটি বিষয়ের কোড এক জায়গায় থাকে, খুঁজতে ও ঠিক করতে সহজ হয়।

## ৩. একটি request কীভাবে কাজ করে

```
Client → urls.py → View → Serializer → Model → MySQL
Client ← JSON  ←──────────┘
```

- **urls.py**: কোন ঠিকানায় কোন view চলবে।
- **View**: কে request করছে, অনুমতি আছে কি না, কী কাজ হবে।
- **Serializer**: ইনপুট ঠিক আছে কি না যাচাই করে, আর object-কে JSON বানায়।
- **Model**: database-এর একটি table।
- **services.py** (শুধু orders-এ): order-এর মূল নিয়ম। API ও Django admin দুটোই এটি ব্যবহার করে।

## ৪. Database সম্পর্ক

```
Category 1 ── অনেক Product 1 ── অনেক ProductImage
User     1 ── 1    Cart    1 ── অনেক CartItem ── Product
User     1 ── অনেক Order   1 ── অনেক OrderItem ── Product
```

- `ForeignKey`: অনেকগুলো জিনিস একটির অধীনে (অনেক product, একটি category)।
- `OneToOneField`: একজনের একটিই (একজন user-এর একটি cart)।
- `PROTECT`: product থাকা category মুছতে দেয় না।
- `CASCADE`: product মুছলে তার ছবির record-ও মুছে যায়।
- `SET_NULL`: product মুছলেও পুরনো order থাকে, শুধু সম্পর্কটি খালি হয়।

## ৫. Login ও JWT

1. Register করলে password সরাসরি রাখা হয় না, **hash** করে রাখা হয়।
2. Login করলে দুটি token পাওয়া যায়।
   - **access** (৩০ মিনিট): প্রতিটি request-এর সাথে `Authorization: Bearer <token>` হিসেবে যায়।
   - **refresh** (৭ দিন): নতুন access token নিতে লাগে।
3. Server token-এর signature দেখে বুঝে নেয় user কে।

Logout API রাখা হয়নি; client token মুছে ফেললেই logout।

আমরা custom User model ব্যবহার করেছি, যাতে username-এর বদলে email দিয়ে login করা যায়।

## ৬. Permission

- সবার জন্য ডিফল্ট: login লাগবে।
- `AllowAny`: registration, login।
- `IsAdminOrReadOnly`: সবাই দেখতে পারে, শুধু admin (`is_staff`) বদলাতে পারে।
- Cart ও order-এ `user=request.user` দিয়ে filter করা হয়। তাই অন্যের order চাইলে **404** আসে।

## ৭. Order তৈরি (সবচেয়ে গুরুত্বপূর্ণ অংশ)

ফাইল: `apps/orders/services.py`

1. Cart খালি কি না দেখা।
2. Product-গুলো **lock** করা (`select_for_update`)।
3. যথেষ্ট stock আছে কি না দেখা।
4. Order ও OrderItem তৈরি, stock কমানো।
5. মোট দাম হিসাব করা, cart খালি করা।

- **`transaction.atomic`**: সব কাজ একসাথে সফল হবে, মাঝখানে সমস্যা হলে কিছুই save হবে না।
- **lock কেন:** stock ১টি, দুজন একই সময়ে order দিল। lock না থাকলে দুজনই পেয়ে যেতে পারে।
- **দাম কোথা থেকে:** database থেকে। client দাম পাঠালেও নেওয়া হয় না।
- **OrderItem-এ নাম ও দাম কপি কেন:** পরে দাম বদলালেও পুরনো order বদলাবে না।

Cancel করলে stock ফেরত যায়। একই order দুবার cancel করা যায় না।

## ৮. Mentor যা জিজ্ঞেস করতে পারেন

**Serializer কেন লাগে?** ইনপুট যাচাই করতে এবং model object-কে JSON-এ রূপান্তর করতে।

**APIView আর ModelViewSet-এর পার্থক্য?** ModelViewSet এক ক্লাসেই পুরো CRUD দেয় (category, product)।
APIView-তে `get`, `post` নিজে লিখতে হয় (cart)।

**PUT আর PATCH?** PUT সব দরকারি field পাঠিয়ে বদলায়, PATCH শুধু যেটুকু পাঠানো হয়।

**`select_related` / `prefetch_related` কেন?** সম্পর্কিত ডেটা একসাথে আনতে, যাতে প্রতিটি product-এর জন্য
আলাদা query না হয় (N+1 সমস্যা)।

**Status code?** 200 সফল, 201 তৈরি হয়েছে, 204 মুছেছে, 400 ভুল ইনপুট, 401 login নেই,
403 অনুমতি নেই, 404 পাওয়া যায়নি, 409 বর্তমান অবস্থার সাথে সংঘর্ষ।

**Migration কী?** Model-এর পরিবর্তন database-এ প্রয়োগ করার ফাইল।

**Swagger কীভাবে তৈরি হয়?** `drf-spectacular` view ও serializer পড়ে নিজে documentation বানায়।

**আর কী যোগ করা যেত?** Search, pagination, online payment, logout, rate limiting।

## ৯. Mentor-কে দেখানোর ক্রম (৫ মিনিট)

1. Swagger খুলে API-র তালিকা দেখান।
2. Admin হিসেবে category ও product তৈরি করুন।
3. Customer হিসেবে cart-এ যোগ করে order দিন।
4. দেখান যে stock কমেছে।
5. Order cancel করে দেখান যে stock ফিরেছে।
6. `services.py` খুলে transaction ও lock ব্যাখ্যা করুন।

## ১০. কোড পড়ার ক্রম

`config/settings.py` → `accounts` → `products` → `cart` → `orders/services.py` → `tests.py` ফাইলগুলো।

## ১১. আগের বড় সংস্করণ থেকে কী বাদ গেছে

Multi-vendor, brand, size/colour variant, address book, profile ও password change, logout,
wishlist, payment, review, dashboard, search/filter, pagination, rate limiting, demo data command,
auto-cancel command এবং GitHub Actions। Product-এর stock এখন সরাসরি Product model-এ থাকে।
