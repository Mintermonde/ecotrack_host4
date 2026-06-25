import random
import os
import sys

# Add parent directory to path so we can import app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db, Product, Category, BlogPost, Recipe, User, UserSettings, ProductReview, generate_password_hash, generate_public_id

from app import update_product_eco_rating

def grade_from_score(score):
    if score >= 90: return 'A+'
    if score >= 80: return 'A'
    if score >= 70: return 'B+'
    if score >= 60: return 'B'
    if score >= 50: return 'C+'
    if score >= 40: return 'C'
    if score >= 30: return 'D'
    return 'F'

def seed_data():
    print('Seeding database...')
    
    # Only seed if empty
    if Product.query.first():
        print('Database already seeded.')
        return
    
    # Create default system user for seeded content
    system_user = User(
        public_id=generate_public_id(),
        username='ecotrack_team',
        email='team@ecotrack.local',
        password_hash=generate_password_hash('system123'),
        email_verified=True
    )
    db.session.add(system_user)
    db.session.flush()
    
    system_settings = UserSettings(user_id=system_user.id)
    db.session.add(system_settings)
    
    # Categories
    categories_data = [
        {'name': 'Молочные продукты', 'slug': 'dairy', 'icon': 'cheese', 'description': 'Молоко, йогурты, сыры, кефир и другие молочные продукты'},
        {'name': 'Напитки', 'slug': 'beverages', 'icon': 'cup', 'description': 'Соки, воды, чай, кофе, безалкогольные напитки'},
        {'name': 'Бакалея', 'slug': 'groceries', 'icon': 'bag', 'description': 'Крупы, макароны, мука, сахар, соль и консервы'},
        {'name': 'Снеки и сладости', 'slug': 'snacks', 'icon': 'cookie', 'description': 'Чипсы, орехи, шоколад, конфеты, печенье'},
        {'name': 'Мясо и рыба', 'slug': 'meat-fish', 'icon': 'fish', 'description': 'Мясо, птица, рыба, морепродукты и колбасы'},
        {'name': 'Фрукты и овощи', 'slug': 'produce', 'icon': 'apple', 'description': 'Свежие и замороженные фрукты, овощи, зелень'},
        {'name': 'Хлеб и выпечка', 'slug': 'bakery', 'icon': 'bread', 'description': 'Хлеб, багеты, круассаны, торты и пироги'},
        {'name': 'Бытовая химия', 'slug': 'household', 'icon': 'spray', 'description': 'Средства для уборки, стирки, мытья посуды'},
    ]
    
    cat_map = {}
    for c in categories_data:
        cat = Category(name=c['name'], slug=c['slug'], icon=c['icon'], description=c['description'])
        db.session.add(cat)
        cat_map[c['slug']] = cat
    
    db.session.commit()
    
    # Refresh to get IDs
    cat_map = {c.slug: c for c in Category.query.all()}
    
    # Products data (50+ items across categories)
    products_data = [
        # Молочные
        {'barcode': '4607004891234', 'name': 'Молоко "Домик в деревне" 3.2% 1л', 'brand': 'Домик в деревне', 'category': 'dairy', 'packaging': 'Перерабатываемый пластик', 'recyclable': True, 'origin': 'Россия, Московская обл.', 'ingredients': 'Молоко цельное, пастеризованное', 'additives': 'Без добавок', 'description': 'Классическое пастеризованное молоко из натурального сырья. Фермерское производство.'},
        {'barcode': '4607004891235', 'name': 'Молоко "Простоквашино" 2.5% 1л', 'brand': 'Простоквашино', 'category': 'dairy', 'packaging': 'Перерабатываемый пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Молоко пастеризованное, жирность 2.5%', 'additives': 'Без добавок', 'description': 'Популярное молоко от известного производителя.'},
        {'barcode': '4607004891236', 'name': 'Молоко "Organic Life" 3.5% 1л', 'brand': 'Organic Life', 'category': 'dairy', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия, Органическое', 'ingredients': 'Органическое молоко, пастеризованное', 'additives': 'Без добавок', 'description': 'Органическое молоко с фермы. Сертифицировано по стандартам органики.'},
        {'barcode': '4607004891237', 'name': 'Йогурт "Активиа" клубника 125г', 'brand': 'Активиа', 'category': 'dairy', 'packaging': 'Пластик', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Молоко, клубника, сахар, закваска, крахмал, ароматизатор', 'additives': 'Пищевые добавки (крахмал, ароматизатор)', 'description': 'Фруктовый йогурт с добавками для вкуса.'},
        {'barcode': '4607004891238', 'name': 'Йогурт греческий натуральный 150г', 'brand': 'Ferma', 'category': 'dairy', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Молоко, закваска греческого йогурта', 'additives': 'Без добавок', 'description': 'Натуральный греческий йогурт без сахара и добавок.'},
        {'barcode': '4607004891239', 'name': 'Сыр "Гауда" 200г', 'brand': 'Сырный дом', 'category': 'dairy', 'packaging': 'Вакуумная пластик', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Молоко, соль, ферменты, закваска', 'additives': 'Без добавок', 'description': 'Классический голландский сорт.'},
        {'barcode': '4607004891240', 'name': 'Сыр "Пармезан" органический 150г', 'brand': 'BioForm', 'category': 'dairy', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Италия', 'ingredients': 'Органическое молоко, соль, ферменты', 'additives': 'Без добавок', 'description': 'Итальянский пармезан из органического молока.'},
        {'barcode': '4607004891241', 'name': 'Творог 5% 300г', 'brand': 'Домик в деревне', 'category': 'dairy', 'packaging': 'Перерабатываемый пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Молоко, закваска', 'additives': 'Без добавок', 'description': 'Классический творог средней жирности.'},
        
        # Напитки
        {'barcode': '4607004891242', 'name': 'Сок апельсиновый 1л', 'brand': 'Добрый', 'category': 'beverages', 'packaging': 'Композитная', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Апельсиновый сок, вода, сахар, консерванты', 'additives': 'Консерванты, подсластители', 'description': 'Апельсиновый сок с добавлением сахара.'},
        {'barcode': '4607004891243', 'name': 'Сок "Rich" апельсин 1л', 'brand': 'Rich', 'category': 'beverages', 'packaging': 'Композитная', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Апельсиновый сок, вода, сахар', 'additives': 'Консерванты', 'description': 'Популярный соковый напиток.'},
        {'barcode': '4607004891244', 'name': 'Сок прямого отжима яблочный 0.5л', 'brand': 'Сады Придонья', 'category': 'beverages', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия, Воронежская обл.', 'ingredients': 'Яблочный сок прямого отжима', 'additives': 'Без добавок', 'description': 'Натуральный сок без добавления сахара и воды.'},
        {'barcode': '4607004891245', 'name': 'Вода минеральная "Ессентуки №4" 1л', 'brand': 'Ессентуки', 'category': 'beverages', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия, Ставропольский край', 'ingredients': 'Минеральная вода природная', 'additives': 'Без добавок', 'description': 'Лечебно-столовая минеральная вода.'},
        {'barcode': '4607004891246', 'name': 'Чай зеленый листовой 100г', 'brand': 'Ahmad Tea', 'category': 'beverages', 'packaging': 'Бумага/Картон + металл', 'recyclable': True, 'origin': 'Шри-Ланка', 'ingredients': 'Чай зеленый цейлонский', 'additives': 'Без добавок', 'description': 'Классический цейлонский зеленый чай.'},
        {'barcode': '4607004891247', 'name': 'Кофе растворимый 95г', 'brand': 'Nescafe', 'category': 'beverages', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Кофе растворимый сублимированный', 'additives': 'Без добавок', 'description': 'Растворимый кофе в стеклянной банке.'},
        {'barcode': '4607004891248', 'name': 'Лимонад домашний 0.5л', 'brand': 'Лимонадник', 'category': 'beverages', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия, Москва', 'ingredients': 'Вода, сахар, лимон, натуральные ароматизаторы', 'additives': 'Натуральные ароматизаторы', 'description': 'Крафтовый лимонад в стеклянной бутылке.'},
        {'barcode': '4607004891249', 'name': 'Кока-Кола 0.5л', 'brand': 'Coca-Cola', 'category': 'beverages', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Вода, сахар, краситель, кофеин, фосфорная кислота', 'additives': 'Краситель E150d, регулятор кислотности', 'description': 'Газированный напиток с высоким содержанием сахара.'},
        
        # Бакалея
        {'barcode': '4607004891250', 'name': 'Гречка ядрица 800г', 'brand': 'Увелка', 'category': 'groceries', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия, Алтай', 'ingredients': 'Крупа гречневая ядрица', 'additives': 'Без добавок', 'description': 'Классическая гречка в бумажной упаковке.'},
        {'barcode': '4607004891251', 'name': 'Рис длиннозерный 1кг', 'brand': 'Мистраль', 'category': 'groceries', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Рис длиннозерный', 'additives': 'Без добавок', 'description': 'Длиннозерный рис для плова.'},
        {'barcode': '4607004891252', 'name': 'Овсянка быстрого приготовления 400г', 'brand': 'Русский холод', 'category': 'groceries', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Овсяные хлопья', 'additives': 'Без добавок', 'description': 'Классические овсяные хлопья для завтрака.'},
        {'barcode': '4607004891253', 'name': 'Макароны из твердых сортов 500г', 'brand': 'Макфа', 'category': 'groceries', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука из твердых сортов пшеницы, вода', 'additives': 'Без добавок', 'description': 'Классические макароны из твердых сортов.'},
        {'barcode': '4607004891254', 'name': 'Мука пшеничная 2кг', 'brand': 'Алейка', 'category': 'groceries', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Пшеничная мука высшего сорта', 'additives': 'Без добавок', 'description': 'Пшеничная мука для выпечки.'},
        {'barcode': '4607004891255', 'name': 'Масло подсолнечное 1л', 'brand': 'Слобода', 'category': 'groceries', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Масло подсолнечное рафинированное дезодорированное', 'additives': 'Без добавок', 'description': 'Классическое подсолнечное масло.'},
        {'barcode': '4607004891256', 'name': 'Масло оливковое Extra Virgin 0.5л', 'brand': 'Borges', 'category': 'groceries', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Испания', 'ingredients': 'Оливковое масло первого холодного отжима', 'additives': 'Без добавок', 'description': 'Испанское оливковое масло высшего качества.'},
        {'barcode': '4607004891257', 'name': 'Консервы рыбные 240г', 'brand': 'Моряна', 'category': 'groceries', 'packaging': 'Металл', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Рыба, соль, масло', 'additives': 'Без добавок', 'description': 'Консервированная рыба в металлической банке.'},
        {'barcode': '4607004891258', 'name': 'Суп быстрого приготовления 70г', 'brand': 'Большая кружка', 'category': 'groceries', 'packaging': 'Композитная', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Вермишель, соль, усилители вкуса, ароматизаторы', 'additives': 'Усилители вкуса, консерванты, красители', 'description': 'Быстрый суп с большим количеством добавок.'},
        
        # Снеки
        {'barcode': '4607004891259', 'name': 'Чипсы картофельные 150г', 'brand': 'Lay\'s', 'category': 'snacks', 'packaging': 'Композитная', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Картофель, пальмовое масло, соль, ароматизаторы', 'additives': 'Пальмовое масло, ароматизаторы, красители', 'description': 'Картофельные чипсы с пальмовым маслом.'},
        {'barcode': '4607004891260', 'name': 'Орехи кешью 100г', 'brand': 'Экопродукт', 'category': 'snacks', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Вьетнам', 'ingredients': 'Кешью натуральный', 'additives': 'Без добавок', 'description': 'Натуральные кешью без обжарки и соли.'},
        {'barcode': '4607004891261', 'name': 'Шоколад молочный 90г', 'brand': 'Алёнка', 'category': 'snacks', 'packaging': 'Бумага/Картон + фольга', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Сахар, какао-масло, молоко, какао-порошок, лецитин', 'additives': 'Эмульгатор (лецитин)', 'description': 'Классический молочный шоколад.'},
        {'barcode': '4607004891262', 'name': 'Шоколад темный 85% 100г', 'brand': 'Baker\'s Choice', 'category': 'snacks', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Бельгия', 'ingredients': 'Какао-бобы, сахар, какао-масло', 'additives': 'Без добавок', 'description': 'Темный шоколад высокого содержания какао.'},
        {'barcode': '4607004891263', 'name': 'Печенье овсяное 300г', 'brand': 'Юбилейное', 'category': 'snacks', 'packaging': 'Пластик + фольга', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Мука, сахар, пальмовое масло, овсяные хлопья, ароматизаторы', 'additives': 'Пальмовое масло, ароматизаторы', 'description': 'Популярное овсяное печенье с пальмовым маслом.'},
        {'barcode': '4607004891264', 'name': 'Сухофрукты ассорти 200г', 'brand': 'Здоровый перекус', 'category': 'snacks', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Узбекистан', 'ingredients': 'Курага, изюм, чернослив без косточки', 'additives': 'Без добавок', 'description': 'Натуральные сухофрукты без сахара и консервантов.'},
        {'barcode': '4607004891265', 'name': 'Мороженое пломбир 100г', 'brand': 'Чистая линия', 'category': 'snacks', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Молоко, сливки, сахар, ванилин', 'additives': 'Натуральный ароматизатор', 'description': 'Классический пломбир без растительных жиров.'},
        {'barcode': '4607004891266', 'name': 'Мороженое эскимо 80г', 'brand': 'Коровка из Кореновки', 'category': 'snacks', 'packaging': 'Композитная', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Молоко, сахар, пальмовое масло, какао, стабилизаторы', 'additives': 'Пальмовое масло, стабилизаторы, эмульгаторы', 'description': 'Эскимо с использованием растительных жиров.'},
        
        # Мясо и рыба
        {'barcode': '4607004891267', 'name': 'Куриное филе 1кг', 'brand': 'Петелинка', 'category': 'meat-fish', 'packaging': 'Вакуумная пластик', 'recyclable': False, 'origin': 'Россия, Белгородская обл.', 'ingredients': 'Филе грудки куриной', 'additives': 'Без добавок', 'description': 'Охлажденное куриное филе в вакууме.'},
        {'barcode': '4607004891268', 'name': 'Филе лосося 400г', 'brand': 'Русское море', 'category': 'meat-fish', 'packaging': 'Вакуумная пластик', 'recyclable': False, 'origin': 'Норвегия', 'ingredients': 'Филе лосося охлажденное', 'additives': 'Без добавок', 'description': 'Свежий норвежский лосось.'},
        {'barcode': '4607004891269', 'name': 'Колбаса вареная докторская 500г', 'brand': 'Микоян', 'category': 'meat-fish', 'packaging': 'Вакуумная пластик', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Свинина, говядина, соль, специи, стабилизаторы', 'additives': 'Стабилизаторы, усилители вкуса', 'description': 'Классическая вареная колбаса с добавками.'},
        {'barcode': '4607004891270', 'name': 'Сосиски молочные 400г', 'brand': 'Мясной двор', 'category': 'meat-fish', 'packaging': 'Вакуумная пластик', 'recyclable': False, 'origin': 'Россия', 'ingredients': 'Свинина, молоко, соль, специи', 'additives': 'Стабилизаторы, консерванты', 'description': 'Сосиски с содержанием молока и консервантов.'},
        {'barcode': '4607004891271', 'name': 'Вареники с картошкой 800г', 'brand': 'Сибирская коллекция', 'category': 'meat-fish', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука, картофель, лук, соль, масло', 'additives': 'Без добавок', 'description': 'Классические сибирские вареники.'},
        {'barcode': '4607004891272', 'name': 'Консервы говядина тушеная 325г', 'brand': 'ГОСТовская', 'category': 'meat-fish', 'packaging': 'Металл', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Говядина, соль, лавровый лист', 'additives': 'Без добавок', 'description': 'Тушенка по ГОСТу в железной банке.'},
        
        # Фрукты и овощи
        {'barcode': '4607004891273', 'name': 'Яблоки Гала 1кг', 'brand': 'Садовод', 'category': 'produce', 'packaging': 'Без упаковки', 'recyclable': True, 'origin': 'Россия, Краснодарский край', 'ingredients': 'Яблоки свежие', 'additives': 'Без добавок', 'description': 'Свежие яблоки без упаковки.'},
        {'barcode': '4607004891274', 'name': 'Бананы 1кг', 'brand': 'Chiquita', 'category': 'produce', 'packaging': 'Без упаковки', 'recyclable': True, 'origin': 'Эквадор', 'ingredients': 'Бананы свежие', 'additives': 'Без добавок', 'description': 'Импортные бананы.'},
        {'barcode': '4607004891275', 'name': 'Картофель 2кг', 'brand': 'Огородник', 'category': 'produce', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Картофель свежий', 'additives': 'Без добавок', 'description': 'Молодой картофель в бумажном мешке.'},
        {'barcode': '4607004891276', 'name': 'Морковь 1кг', 'brand': 'Огородник', 'category': 'produce', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Морковь свежая', 'additives': 'Без добавок', 'description': 'Свежая морковь в сетке.'},
        {'barcode': '4607004891277', 'name': 'Замороженная смесь овощей 400г', 'brand': '4 сезона', 'category': 'produce', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Брокколи, цветная капуста, морковь, стручковая фасоль', 'additives': 'Без добавок', 'description': 'Замороженная овощная смесь.'},
        {'barcode': '4607004891278', 'name': 'Салат айсберг 1шт', 'brand': 'Fresh Green', 'category': 'produce', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Салат айсберг свежий', 'additives': 'Без добавок', 'description': 'Свежий салат айсберг в упаковке.'},
        {'barcode': '4607004891279', 'name': 'Авокадо 1шт', 'brand': 'AvoCo', 'category': 'produce', 'packaging': 'Без упаковки', 'recyclable': True, 'origin': 'Мексика', 'ingredients': 'Авокадо свежее', 'additives': 'Без добавок', 'description': 'Свежий авокадо.'},
        
        # Хлеб и выпечка
        {'barcode': '4607004891280', 'name': 'Багет французский 250г', 'brand': 'Каравай', 'category': 'bakery', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия, Москва', 'ingredients': 'Мука, вода, соль, дрожжи', 'additives': 'Без добавок', 'description': 'Классический французский багет в бумажном пакете.'},
        {'barcode': '4607004891281', 'name': 'Хлеб бородинский 400г', 'brand': 'Каравай', 'category': 'bakery', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Ржаная мука, вода, солод, соль, кориандр', 'additives': 'Без добавок', 'description': 'Классический бородинский хлеб.'},
        {'barcode': '4607004891282', 'name': 'Булочки сдобные 4шт', 'brand': 'Хлебный дом', 'category': 'bakery', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука, сахар, масло, яйца, дрожжи', 'additives': 'Ароматизаторы', 'description': 'Сдобные булочки с добавками.'},
        {'barcode': '4607004891283', 'name': 'Пирог с яблоками 500г', 'brand': 'Пирогов', 'category': 'bakery', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука, яблоки, сахар, масло, яйца', 'additives': 'Без добавок', 'description': 'Домашний пирог с яблоками.'},
        {'barcode': '4607004891284', 'name': 'Торт Наполеон 800г', 'brand': 'Сладкая жизнь', 'category': 'bakery', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука, сливочное масло, сахар, яйца, консерванты', 'additives': 'Консерванты, стабилизаторы', 'description': 'Торт с консервантами для длительного хранения.'},
        {'barcode': '4607004891285', 'name': 'Печенье домашнее 300г', 'brand': 'Бабушкина печь', 'category': 'bakery', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Мука, сахар, масло, яйца, ванилин', 'additives': 'Натуральный ароматизатор', 'description': 'Простое домашнее печенье.'},
        
        # Бытовая химия
        {'barcode': '4607004891286', 'name': 'Порошок стиральный 3кг', 'brand': 'Tide', 'category': 'household', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'ПАВ, энзимы, отбеливатель, ароматизаторы, фосфаты', 'additives': 'Фосфаты, ароматизаторы, консерванты', 'description': 'Классический стиральный порошок с фосфатами.'},
        {'barcode': '4607004891287', 'name': 'Гель для стирки 1.5л', 'brand': 'Frosch', 'category': 'household', 'packaging': 'Перерабатываемый пластик', 'recyclable': True, 'origin': 'Германия', 'ingredients': 'Растительные ПАВ, энзимы, натуральные ароматизаторы', 'additives': 'Натуральные компоненты', 'description': 'Экологичный гель для стирки на растительной основе.'},
        {'barcode': '4607004891288', 'name': 'Средство для мытья посуды 500мл', 'brand': 'Fairy', 'category': 'household', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'ПАВ, консерванты, ароматизаторы, красители', 'additives': 'Синтетические ПАВ, консерванты', 'description': 'Средство для мытья посуды с ароматом.'},
        {'barcode': '4607004891289', 'name': 'Экологичное средство для посуды 500мл', 'brand': 'Ecover', 'category': 'household', 'packaging': 'Перерабатываемый пластик', 'recyclable': True, 'origin': 'Бельгия', 'ingredients': 'Растительные ПАВ, натуральные эфирные масла', 'additives': 'Натуральные компоненты', 'description': 'Экологичное средство для мытья посуды.'},
        {'barcode': '4607004891290', 'name': 'Универсальный спрей 500мл', 'brand': 'Mr. Proper', 'category': 'household', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'ПАВ, растворители, ароматизаторы, консерванты', 'additives': 'Синтетические компоненты, консерванты', 'description': 'Универсальный чистящий спрей.'},
        {'barcode': '4607004891291', 'name': 'Средство для уборки на основе уксуса 500мл', 'brand': 'Уксусная свежесть', 'category': 'household', 'packaging': 'Стекло', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Уксус, вода, натуральные эфирные масла', 'additives': 'Натуральные компоненты', 'description': 'Натуральное средство для уборки на основе уксуса.'},
        {'barcode': '4607004891292', 'name': 'Мыло хозяйственное 200г', 'brand': 'Доброе дело', 'category': 'household', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Натуральное мыло, оливковое масло', 'additives': 'Без добавок', 'description': 'Натуральное хозяйственное мыло.'},
        {'barcode': '4607004891293', 'name': 'Туалетная бумага 4 рулона', 'brand': 'Zewa', 'category': 'household', 'packaging': 'Пластик', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Целлюлоза, отбеливатели, ароматизаторы', 'additives': 'Химические отбеливатели, ароматизаторы', 'description': 'Туалетная бумага с отбеливателями.'},
        {'barcode': '4607004891294', 'name': 'Туалетная бумага переработанная 4 рулона', 'brand': 'GreenPaper', 'category': 'household', 'packaging': 'Бумага/Картон', 'recyclable': True, 'origin': 'Россия', 'ingredients': 'Переработанная целлюлоза, натуральные отбеливатели', 'additives': 'Натуральные компоненты', 'description': 'Экологичная туалетная бумага из переработанных материалов.'},
    ]
    
    product_objects = []
    for p in products_data:
        product = Product(
            barcode=p['barcode'],
            name=p['name'],
            brand=p['brand'],
            category_id=cat_map[p['category']].id,
            packaging_type=p['packaging'],
            packaging_recyclable=p.get('recyclable', False),
            origin=p.get('origin', ''),
            ingredients=p['ingredients'],
            additives=p.get('additives', ''),
            description=p['description']
        )
        db.session.add(product)
        product_objects.append(product)
    
    db.session.commit()
    
    # Create test users
    test_users = []
    for i, (username, email) in enumerate([
        ('aleksey_p', 'aleksey@test.local'),
        ('maria_s', 'maria@test.local'),
        ('dmitry_v', 'dmitry@test.local')
    ], 1):
        user = User(
            public_id=generate_public_id(),
            username=username,
            email=email,
            password_hash=generate_password_hash('test123'),
            email_verified=True
        )
        db.session.add(user)
        db.session.flush()
        settings = UserSettings(user_id=user.id)
        db.session.add(settings)
        test_users.append(user)
    
    db.session.commit()
    
    # Seed test reviews to demonstrate dynamic ratings across all grades (A+ to E)
    review_data = [
        # HIGH reviews (A+ to A) -> dynamic score 90-100
        {'product_idx': 2, 'user_idx': 0, 'taste': 18, 'ingredients': 20, 'packaging': 19, 'value': 17, 'overall': 19, 'text': 'Потрясающий органический продукт! Вкус натуральный, упаковка стеклянная — перерабатывается. Рекомендую всем.'},
        {'product_idx': 44, 'user_idx': 1, 'taste': 19, 'ingredients': 18, 'packaging': 20, 'value': 18, 'overall': 18, 'text': 'Экологичная туалетная бумага из переработанных материалов. Отличная идея! Буду брать только её.'},
        {'product_idx': 13, 'user_idx': 2, 'taste': 17, 'ingredients': 19, 'packaging': 18, 'value': 16, 'overall': 18, 'text': 'Оливковое масло высшего качества. Стеклянная бутылка, натуральный состав. Лучшее из того, что пробовал.'},
        {'product_idx': 36, 'user_idx': 0, 'taste': 18, 'ingredients': 17, 'packaging': 19, 'value': 17, 'overall': 19, 'text': 'Бородинский хлеб в бумажной упаковке. Натуральные ингредиенты, без консервантов. Обожаю этот хлеб.'},
        {'product_idx': 25, 'user_idx': 1, 'taste': 20, 'ingredients': 18, 'packaging': 17, 'value': 18, 'overall': 17, 'text': 'Классические гречка и макароны в бумажной упаковке. Натуральный состав, удобная упаковка для переработки.'},
        
        # MEDIUM reviews (B+ to C) -> dynamic score 50-79
        {'product_idx': 0, 'user_idx': 0, 'taste': 14, 'ingredients': 13, 'packaging': 12, 'value': 15, 'overall': 13, 'text': 'Неплохое молоко, но упаковка пластиковая. Вкус стандартный, цена приемлемая.'},
        {'product_idx': 1, 'user_idx': 1, 'taste': 12, 'ingredients': 12, 'packaging': 10, 'value': 14, 'overall': 12, 'text': 'Обычное молоко, ничего особенного. Упаковка перерабатывается, это плюс.'},
        {'product_idx': 20, 'user_idx': 2, 'taste': 10, 'ingredients': 11, 'packaging': 8, 'value': 12, 'overall': 10, 'text': 'Мороженое слишком сладкое. Стеклянная банка хороша, но состав мог бы быть лучше.'},
        {'product_idx': 31, 'user_idx': 0, 'taste': 11, 'ingredients': 10, 'packaging': 9, 'value': 13, 'overall': 11, 'text': 'Куриное филе в вакууме. Неплохое качество, но упаковка неперерабатываемая. Средний продукт.'},
        {'product_idx': 47, 'user_idx': 1, 'taste': 9, 'ingredients': 10, 'packaging': 11, 'value': 8, 'overall': 10, 'text': 'Универсальный спрей для уборки. Работает, но много синтетики. Поищу более экологичный вариант.'},
        
        # LOW reviews (D to E/F) -> dynamic score 0-49
        {'product_idx': 3, 'user_idx': 0, 'taste': 6, 'ingredients': 5, 'packaging': 4, 'value': 7, 'overall': 5, 'text': 'Слишком много добавок и крахмала. Пластиковая упаковка не перерабатывается. Не рекомендую.'},
        {'product_idx': 8, 'user_idx': 1, 'taste': 5, 'ingredients': 4, 'packaging': 3, 'value': 6, 'overall': 5, 'text': 'Композитная упаковка — это бедствие. Состав полон сахара и консервантов. Не покупайте.'},
        {'product_idx': 15, 'user_idx': 2, 'taste': 7, 'ingredients': 6, 'packaging': 5, 'value': 8, 'overall': 6, 'text': 'Чипсы с пальмовым маслом. Вкусно, но экологически это катастрофа. Композитная упаковка вообще ужас.'},
        {'product_idx': 22, 'user_idx': 0, 'taste': 4, 'ingredients': 3, 'packaging': 4, 'value': 5, 'overall': 4, 'text': 'Быстрый суп — полная химия. Усилители вкуса, консерванты, красители. Упаковка не перерабатывается.'},
        {'product_idx': 52, 'user_idx': 1, 'taste': 5, 'ingredients': 4, 'packaging': 6, 'value': 7, 'overall': 5, 'text': 'Стиральный порошок с фосфатами. Стирает хорошо, но вредит экологии. Буду менять на экологичный.'},
    ]
    
    for r in review_data:
        product = product_objects[r['product_idx']]
        user = test_users[r['user_idx']]
        review = ProductReview(
            user_id=user.id,
            product_id=product.id,
            taste_score=r['taste'],
            ingredients_score=r['ingredients'],
            packaging_score=r['packaging'],
            value_score=r['value'],
            overall_score=r['overall'],
            review_text=r['text']
        )
        db.session.add(review)
    
    db.session.commit()
    
    # Update cached eco scores for all products
    for product in product_objects:
        update_product_eco_rating(product)
    db.session.commit()
    
    # Blog posts
    blog_data = [
        {
            'title': 'Как читать этикетки: 5 правил осознанного потребления',
            'slug': 'how-to-read-labels',
            'content': 'Правильное чтение этикеток — ключ к осознанному потреблению. Во-первых, обращайте внимание на состав: чем короче список ингредиентов, тем лучше. Во-вторых, смотрите на упаковку: предпочтительнее стекло и перерабатываемый пластик. В-третьих, проверяйте наличие пальмового масла и искусственных добавок. В-четвертых, изучайте страну происхождения. В-пятых, не ведитесь на маркетинговые лозунги — проверяйте сертификаты.',
            'author': 'Елена Соколова, нутрициолог',
            'category': 'Образование',
            'image_url': '/static/images/blog-labels.jpg'
        },
        {
            'title': 'Пальмовое масло: правда и мифы',
            'slug': 'palm-oil-truth',
            'content': 'Пальмовое масло — один из самых спорных продуктов в пищевой промышленности. Оно дешевое, удобное в производстве, но связано с вырубкой тропических лесов и нарушением прав коренных народов. С экологической точки зрения его использование снижает эко-рейтинг продукта. Многие производители уже отказываются от пальмового масла в пользу подсолнечного и оливкового.',
            'author': 'Иван Петров, эколог',
            'category': 'Экология',
            'image_url': '/static/images/blog-palm.jpg'
        },
        {
            'title': 'Экологичная упаковка: от пластика к возобновляемым материалам',
            'slug': 'eco-packaging',
            'content': 'Пластиковая упаковка — главный источник мусора в океанах. Переход на стекло, металл и переработанные материалы может снизить экологический след на 40-60%. В Европе уже запрещены одноразовые пластиковые изделия. Российские производители тоже постепенно внедряют экологичные альтернативы: крахмальные пакеты, папировку, бамбуковую упаковку.',
            'author': 'Мария Козлова, эксперт по устойчивому развитию',
            'category': 'Экология',
            'image_url': '/static/images/blog-packaging.jpg'
        },
        {
            'title': 'Органические продукты: стоят ли они своих денег?',
            'slug': 'organic-products',
            'content': 'Органические продукты производятся без синтетических пестицидов, удобрений и ГМО. Они обычно имеют более высокий эко-рейтинг благодаря бережному отношению к почве и экосистемам. Исследования показывают, что органические продукты содержат больше антиоксидантов. Однако они стоят дороже. Компромисс — выбирать органику для продуктов, которые вы едите больше всего.',
            'author': 'Елена Соколова, нутрициолог',
            'category': 'Здоровье',
            'image_url': '/static/images/blog-organic.jpg'
        },
        {
            'title': 'Локальные продукты vs импорт: что выгоднее планете?',
            'slug': 'local-vs-import',
            'content': 'Выбор локальных продуктов сокращает углеродный след от транспортировки на 20-30%. К тому же локальные фермеры чаще используют сезонные овощи и фрукты, что снижает потребление энергии на хранение. Импортные продукты иногда имеют более высокие стандарты качества, но их экологический след от транспортировки часто перевешивает эти преимущества.',
            'author': 'Иван Петров, эколог',
            'category': 'Экология',
            'image_url': '/static/images/blog-local.jpg'
        }
    ]
    
    for b in blog_data:
        post = BlogPost(
            title=b['title'],
            slug=b['slug'],
            content=b['content'],
            author_id=system_user.id,
            category=b['category'],
            image_url=b['image_url']
        )
        db.session.add(post)
    
    # Recipes
    recipes_data = [
        {
            'title': 'Салат из авокадо и киноа',
            'slug': 'avocado-quinoa-salad',
            'description': 'Питательный салат с высоким содержанием белка и полезных жиров.',
            'ingredients': 'Киноа 200г, авокадо 2шт, помидоры черри 150г, огурец 1шт, лимонный сок, оливковое масло, соль, перец.',
            'instructions': '1. Отварите киноа согласно инструкции. 2. Нарежьте авокадо, помидоры и огурец. 3. Смешайте все ингредиенты. 4. Заправьте оливковым маслом и лимонным соком.',
            'tags': 'веган, обед, легко',
            'eco_score': 85,
            'calories': 420
        },
        {
            'title': 'Овощное рагу с брокколи',
            'slug': 'vegetable-stew',
            'description': 'Легкое и полезное рагу из сезонных овощей.',
            'ingredients': 'Брокколи 300г, морковь 2шт, цветная капуста 200г, лук 1шт, чеснок 2 зубчика, оливковое масло, соль, специи.',
            'instructions': '1. Нарежьте все овощи. 2. Обжарьте лук и чеснок на оливковом масле. 3. Добавьте остальные овощи и тушите 15 минут. 4. Приправьте специями.',
            'tags': 'веган, ужин, быстро',
            'eco_score': 90,
            'calories': 280
        },
        {
            'title': 'Гречневая каша с овощами',
            'slug': 'buckwheat-veggies',
            'description': 'Классическая русская каша с обжаренными овощами.',
            'ingredients': 'Гречка 200г, морковь 1шт, лук 1шт, шампиньоны 200г, масло подсолнечное, соль.',
            'instructions': '1. Отварите гречку. 2. Обжарьте нарезанные овощи и грибы. 3. Смешайте с гречкой. 4. Добавьте соль по вкусу.',
            'tags': 'веган, обед, традиционное',
            'eco_score': 88,
            'calories': 350
        },
        {
            'title': 'Смузи из ягод и шпината',
            'slug': 'berry-spinach-smoothie',
            'description': 'Энергетический смузи с антиоксидантами.',
            'ingredients': 'Шпинат 100г, банан 1шт, замороженные ягоды 150г, миндальное молоко 200мл, мед 1ч.л.',
            'instructions': '1. Вымойте шпинат. 2. Сложите все ингредиенты в блендер. 3. Взбивайте до однородной консистенции. 4. Подавайте сразу.',
            'tags': 'веган, завтрак, быстро',
            'eco_score': 82,
            'calories': 210
        }
    ]
    
    for r in recipes_data:
        recipe = Recipe(
            title=r['title'],
            slug=r['slug'],
            description=r['description'],
            instructions=r['instructions'],
            tags=r['tags'],
            eco_score=r['eco_score'],
            calories=r.get('calories'),
            author_id=system_user.id
        )
        db.session.add(recipe)
    
    db.session.commit()
    print(f'Seeded: {Product.query.count()} products, {Category.query.count()} categories, {BlogPost.query.count()} posts, {Recipe.query.count()} recipes, {User.query.count()} users, {ProductReview.query.count()} reviews')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
