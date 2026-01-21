import json
import random
import re
from collections import defaultdict
import hashlib

def load_products(file_path):
    """Load and parse the yogateria products JSON file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['products']

def extract_product_info(product):
    """Extract relevant information from a product"""
    info = {
        'id': product.get('id', ''),
        'title': product.get('title', ''),
        'subtitle': product.get('subtitle', ''),
        'description': product.get('description', ''),
        'handle': product.get('handle', ''),
        'origin_country': product.get('origin_country', 'BR'),
        'material': product.get('material', ''),
        'variants': [],
        'options': []
    }

    # Extract variants information
    if 'variants' in product:
        for variant in product['variants']:
            variant_info = {
                'title': variant.get('title', ''),
                'sku': variant.get('sku', ''),
                'options': []
            }
            if 'options' in variant:
                for opt in variant['options']:
                    variant_info['options'].append({
                        'title': opt.get('option', {}).get('title', ''),
                        'value': opt.get('value', '')
                    })
            info['variants'].append(variant_info)

    # Extract options information
    if 'options' in product:
        for option in product['options']:
            info['options'].append({
                'title': option.get('title', ''),
                'values': [val.get('value', '') for val in option.get('values', [])]
            })

    return info

def categorize_products(products):
    """Categorize products by type and features"""
    categories = defaultdict(list)
    price_ranges = {'budget': [], 'mid': [], 'premium': []}

    for product in products:
        title = product.get('title', '').lower() if product.get('title') else ''
        description = product.get('description', '').lower() if product.get('description') else ''

        # Categorize by type
        if 'tapete' in title or 'mat' in title:
            categories['mats'].append(product)
        elif 'zafu' in title or 'almofada' in title or 'cushion' in title:
            categories['cushions'].append(product)
        elif 'bolster' in title:
            categories['bolsters'].append(product)
        elif 'bloco' in title or 'block' in title:
            categories['blocks'].append(product)
        elif 'incenso' in title or 'incense' in title:
            categories['incense'].append(product)
        elif 'vela' in title or 'candle' in title:
            categories['candles'].append(product)
        elif 'perfume' in title or 'perfume' in title:
            categories['perfumes'].append(product)
        elif 'kit' in title:
            categories['kits'].append(product)
        elif 'livro' in title or 'book' in title:
            categories['books'].append(product)
        elif 'roupa' in title or 'legging' in title or 'top' in title or 'camiseta' in title:
            categories['clothing'].append(product)
        else:
            categories['other'].append(product)

    return categories

def generate_question_types():
    """Generate different types of questions"""
    return {
        'product_info': [
            "What is the {product}?",
            "Can you tell me about the {product}?",
            "What are the features of {product}?",
            "Describe the {product} please",
            "What's included in the {product}?"
        ],
        'usage': [
            "How do I use the {product}?",
            "Is the {product} good for beginners?",
            "Can I use {product} for yoga?",
            "Can I use {product} for meditation?",
            "What are the benefits of using {product}?"
        ],
        'specifications': [
            "Where is the {product} made?",
            "What material is {product} made from?",
            "What size is the {product}?",
            "Is {product} machine washable?",
            "Does {product} have different colors?"
        ],
        'suggestions': [
            "What {category} would you recommend for beginners?",
            "Which {category} is best for meditation?",
            "Can you suggest a {category} for daily practice?",
            "What's a good {category} for home yoga?",
            "Recommend me a {category} for comfort"
        ],
        'comparisons': [
            "What's the difference between {product1} and {product2}?",
            "Which is better: {product1} or {product2}?",
            "Compare {product1} and {product2}",
            "How does {product1} compare to {product2}?"
        ],
        'pricing': [
            "What's the cheapest {category}?",
            "What's the most expensive {category}?",
            "Show me budget-friendly {category}",
            "What are your premium {category} options?"
        ]
    }

def generate_unique_questions(products, categories, num_examples=10000):
    """Generate unique questions and answers"""
    question_types = generate_question_types()
    conversations = []
    used_questions = set()

    # Extract product names for comparisons
    product_names = [p['title'] for p in products]

    for i in range(num_examples):
        conversation = None
        max_attempts = 50
        attempt = 0

        while conversation is None and attempt < max_attempts:
            try:
                question_type = random.choice(list(question_types.keys()))

                if question_type == 'product_info':
                    product = random.choice(products)
                    template = random.choice(question_types['product_info'])
                    question = template.format(product=product['title'])
                    answer = generate_product_info_answer(product)
                    thinking = f"I need to provide information about {product['title']}. Looking at the product details, I should describe its main features, purpose, and key benefits based on the description and specifications available."

                elif question_type == 'usage':
                    product = random.choice(products)
                    template = random.choice(question_types['usage'])
                    question = template.format(product=product['title'])
                    answer = generate_usage_answer(product)
                    thinking = f"The user is asking about usage of {product['title']}. I should explain how this product is typically used in yoga or meditation practice, considering its design and features."

                elif question_type == 'specifications':
                    product = random.choice(products)
                    template = random.choice(question_types['specifications'])
                    question = template.format(product=product['title'])
                    answer = generate_spec_answer(product)
                    thinking = f"For specifications about {product['title']}, I need to check the product details for origin country, materials, size information, care instructions, and available variants."

                elif question_type == 'suggestions':
                    category = random.choice(list(categories.keys()))
                    if categories[category]:
                        template = random.choice(question_types['suggestions'])
                        question = template.format(category=category.title())
                        answer = generate_suggestion_answer(categories[category], category)
                        thinking = f"The user wants a suggestion for {category}. I should recommend products based on their suitability for the intended use, considering factors like comfort, durability, and user experience."

                elif question_type == 'comparisons':
                    if len(products) >= 2:
                        product1, product2 = random.sample(products, 2)
                        template = random.choice(question_types['comparisons'])
                        question = template.format(product1=product1['title'], product2=product2['title'])
                        answer = generate_comparison_answer(product1, product2)
                        thinking = f"Comparing {product1['title']} and {product2['title']}. I need to highlight their differences in design, materials, intended use, and benefits to help the user make an informed decision."

                elif question_type == 'pricing':
                    category = random.choice(list(categories.keys()))
                    if categories[category]:
                        template = random.choice(question_types['pricing'])
                        question = template.format(category=category.title())
                        answer = generate_pricing_answer(categories[category], category)
                        thinking = f"The user is asking about pricing for {category} products. Since pricing data isn't available, I should provide general guidance about value ranges and recommend based on features rather than cost."

                # Check uniqueness
                question_hash = hashlib.md5(question.encode()).hexdigest()
                if question_hash not in used_questions:
                    used_questions.add(question_hash)
                    conversation = create_conversation(question, answer, thinking)
                else:
                    attempt += 1
                    continue

            except Exception as e:
                attempt += 1
                continue

        if conversation:
            conversations.append(conversation)

        if (i + 1) % 1000 == 0:
            print(f"Generated {i + 1} conversations...")

    return conversations

def generate_product_info_answer(product):
    """Generate answer for product information questions"""
    title = product.get('title', 'Unknown Product')
    subtitle = product.get('subtitle', '')
    description = product.get('description', '')

    # Extract key features from description
    features = []
    desc_lower = description.lower() if description else ''
    if 'yoga' in desc_lower:
        features.append('designed for yoga practice')
    if 'meditation' in desc_lower or 'meditar' in desc_lower:
        features.append('ideal for meditation')
    if 'comfort' in desc_lower or 'conforto' in desc_lower:
        features.append('provides comfort and support')
    if 'natural' in desc_lower:
        features.append('made with natural materials')

    answer = f"Certainly! The {title} is designed for yoga and meditation practice."
    if subtitle:
        answer += f" {subtitle}"
    if description:
        # Take first 2-3 sentences of description
        sentences = description.split('.')[:3]
        answer += ' ' + '. '.join(sentences) + '.'
    if features:
        answer += f" Key features include: {', '.join(features)}."

    return answer

def generate_usage_answer(product):
    """Generate answer for usage questions"""
    title = product.get('title', 'Unknown Product')
    description = product.get('description', '').lower() if product.get('description') else ''

    answer = ""

    if 'beginners' in description or 'iniciante' in description:
        answer += f"Absolutely! The {title} is ideal for beginners as it provides comfortable support and helps maintain proper posture during yoga and meditation."
    else:
        answer += f"Yes, the {title} is perfect for yoga practice, providing cushioning and support during seated poses and meditation."

    # Add specific usage based on product type
    if 'tapete' in title.lower() or 'mat' in title.lower():
        answer += " Use it as a stable surface for your yoga asanas and meditation practice."
    elif 'zafu' in title.lower() or 'almofada' in title.lower():
        answer += " It elevates your hips for better spinal alignment and comfort during extended meditation sessions."
    elif 'bolster' in title.lower():
        answer += " Perfect for restorative yoga poses and providing support during relaxation."
    elif 'incenso' in title.lower():
        answer += " Light it during your meditation practice to create a calming atmosphere."

    return answer

def generate_spec_answer(product):
    """Generate answer for specification questions"""
    title = product.get('title', 'Unknown Product')

    # Origin country
    country = product.get('origin_country', 'BR')
    if country == 'BR':
        country_name = 'Brazil'
    else:
        country_name = country

    # Material
    material = product.get('material', '')
    if not material:
        # Try to extract from description
        desc = product.get('description', '').lower() if product.get('description') else ''
        if 'algod' in desc:
            material = 'cotton'
        elif 'cork' in desc or 'cortica' in desc:
            material = 'cork'
        elif 'kapok' in desc or 'paina' in desc:
            material = 'kapok fiber'

    # Size (try to extract from description)
    desc = product.get('description', '').lower() if product.get('description') else ''
    size_match = re.search(r'(\d+(?:\.\d+)?\s*(?:mm|cm|m))', desc)
    size = size_match.group(1) if size_match else None

    # Washable
    is_washable = 'washable' in desc or 'lav' in desc

    # Colors/variants
    has_variants = len(product.get('options', [])) > 0

    answer = f"The {title} is made in {country_name}."

    if material:
        answer += f" It's made from {material}."

    if size:
        answer += f" The size is {size}."

    if is_washable:
        answer += " The cover is removable and machine washable at temperatures up to 30°C."

    if has_variants:
        answer += " It comes in different colors and designs."

    return answer

def generate_suggestion_answer(products_in_category, category):
    """Generate suggestion answers"""
    if not products_in_category:
        return f"I don't have specific {category} recommendations at the moment."

    # Pick 2-3 random products from the category
    suggestions = random.sample(products_in_category, min(3, len(products_in_category)))

    answer = f"For {category}, I recommend:"

    for product in suggestions:
        title = product['title']
        features = []

        desc = product.get('description', '').lower()
        if 'beginner' in desc or 'iniciante' in desc:
            features.append('great for beginners')
        if 'comfort' in desc or 'conforto' in desc:
            features.append('comfortable')
        if 'natural' in desc:
            features.append('natural materials')

        answer += f" {title}"
        if features:
            answer += f" ({', '.join(features)})"
        answer += ";"

    answer = answer.rstrip(';') + "."

    return answer

def generate_comparison_answer(product1, product2):
    """Generate comparison answers"""
    title1 = product1.get('title', 'Unknown Product 1')
    title2 = product2.get('title', 'Unknown Product 2')

    # Extract key differences
    desc1 = product1.get('description', '').lower() if product1.get('description') else ''
    desc2 = product2.get('description', '').lower() if product2.get('description') else ''

    differences = []

    # Material differences
    mat1 = product1.get('material', '')
    mat2 = product2.get('material', '')
    if mat1 and mat2 and mat1 != mat2:
        differences.append(f"{title1} is made from {mat1} while {title2} uses {mat2}")

    # Size differences
    size1_match = re.search(r'(\d+(?:\.\d+)?\s*(?:mm|cm|m))', desc1)
    size2_match = re.search(r'(\d+(?:\.\d+)?\s*(?:mm|cm|m))', desc2)
    if size1_match and size2_match:
        differences.append(f"{title1} measures {size1_match.group(1)} compared to {title2}'s {size2_match.group(1)}")

    # Feature differences
    if 'meditation' in desc1 and 'meditation' not in desc2:
        differences.append(f"{title1} is specifically designed for meditation")
    if 'yoga' in desc1 and 'yoga' not in desc2:
        differences.append(f"{title1} is optimized for yoga practice")

    if differences:
        answer = f"Here's how {title1} and {title2} compare: {'; '.join(differences)}."
    else:
        answer = f"Both {title1} and {title2} are high-quality yoga and meditation products. {title1} and {title2} offer similar functionality but may differ in design and specific features. I'd recommend choosing based on your personal preferences and practice needs."

    return answer

def generate_pricing_answer(products_in_category, category):
    """Generate pricing-related answers"""
    if not products_in_category:
        return f"I don't have pricing information for {category} products at the moment."

    # Since we don't have actual pricing, provide general guidance
    answer = f"For {category}, we offer various options to suit different budgets. "

    # Categorize by assumed price ranges based on features
    budget_features = ['eco', 'basic', 'standard']
    premium_features = ['premium', 'maharaja', 'luxury', 'goloka']

    budget_products = []
    premium_products = []

    for product in products_in_category:
        title = product.get('title', '').lower() if product.get('title') else ''
        desc = product.get('description', '').lower() if product.get('description') else ''

        is_budget = any(feature in title or feature in desc for feature in budget_features)
        is_premium = any(feature in title or feature in desc for feature in premium_features)

        if is_budget:
            budget_products.append(product['title'])
        elif is_premium:
            premium_products.append(product['title'])

    if budget_products:
        answer += f"Our more affordable {category} options include: {', '.join(budget_products[:2])}. "

    if premium_products:
        answer += f"For premium quality, consider: {', '.join(premium_products[:2])}. "

    answer += "All our products are designed with quality and sustainability in mind."

    return answer

def create_conversation(question, answer, thinking):
    """Create a conversation in the required format"""
    return [
        {
            "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
            "role": "system",
            "thinking": None
        },
        {
            "content": question,
            "role": "user",
            "thinking": None
        },
        {
            "content": answer,
            "role": "assistant",
            "thinking": thinking
        }
    ]

def main():
    print("Loading products...")
    products = load_products('/Users/tirthpatel/Downloads/lisco_chatbot/saas/yogateria_products.json')

    print(f"Loaded {len(products)} products")

    print("Categorizing products...")
    categories = categorize_products(products)

    print("Generating conversations...")
    conversations = generate_unique_questions(products, categories, 10000)

    print(f"Generated {len(conversations)} unique conversations")

    print("Saving to file...")
    with open('/Users/tirthpatel/Downloads/lisco_chatbot/saas/Finetune/yogateria_enhanced_dataset.jsonl', 'w', encoding='utf-8') as f:
        for conv in conversations:
            json.dump(conv, f, ensure_ascii=False)
            f.write('\n')

    print("Dataset generation complete!")

if __name__ == "__main__":
    main()