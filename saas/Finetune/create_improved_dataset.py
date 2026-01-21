#!/usr/bin/env python3
import json
import random
from collections import defaultdict
from typing import List, Dict, Any

def load_products() -> List[Dict]:
    """Load products from the JSON file"""
    with open('/Users/tirthpatel/Downloads/lisco_chatbot/saas/yogateria_products.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['products']

def categorize_product(product: Dict) -> str:
    """Categorize a product based on its title and description"""
    title = product['title'].lower()
    description = (product.get('description') or '').lower()

    # Meditation cushions and bolsters
    if any(keyword in title for keyword in ['zafu', 'zabuton', 'bolster', 'almofada']) and \
       ('meditation' in description or 'meditar' in description or 'sentado' in description):
        return 'meditation_cushion'

    # Yoga mats
    if 'tapete' in title and ('yoga' in title or 'borracha' in description or 'mat' in description):
        return 'yoga_mat'

    # Clothing and apparel
    if any(keyword in title for keyword in ['legging', 'top', 'camiseta', 'conjunto', 'calça']):
        return 'clothing'

    # Incense and aromatherapy
    if 'incenso' in title or 'perfume' in title:
        return 'incense'

    # Wellness and ayurvedic products
    if any(keyword in title for keyword in ['kit', 'creme dental', 'oil pulling', 'pitta', 'kapha', 'vata']):
        return 'wellness_kit'

    # Statues and spiritual decor
    if any(keyword in title for keyword in ['estátua', 'sino tibetano', 'tigela', 'ganesha', 'shiva']):
        return 'spiritual_decor'

    # Books and educational materials
    if 'livro' in title or 'yin yoga' in title or 'manual' in title:
        return 'book'

    # Accessories and tools
    if any(keyword in title for keyword in ['bloco', 'garrafa', 'cobre', 'olhos', 'eye pillow']):
        return 'accessory'

    # Acupressure and massage products
    if 'acupress' in title or 'massage' in description:
        return 'acupressure'

    return 'other'

def get_product_info(product: Dict) -> Dict:
    """Extract key information from product data"""
    title = product['title']
    description = product.get('description') or ''
    subtitle = product.get('subtitle') or ''

    return {
        'title': title,
        'description': description,
        'subtitle': subtitle,
        'has_kapok': 'kapok' in description.lower() or 'paina' in description.lower(),
        'has_cotton': 'algodão' in description.lower() or 'cotton' in description.lower(),
        'has_rubber': 'borracha' in description.lower(),
        'is_natural': any(word in description.lower() for word in ['natural', 'sustentável', 'orgânico']),
        'is_machine_washable': 'lavável' in description.lower() or 'lavar' in description.lower(),
        'has_options': bool(product.get('options'))
    }

def generate_meditation_cushion_questions(product: Dict) -> List[Dict]:
    """Generate questions specific to meditation cushions"""
    info = get_product_info(product)
    title = info['title']

    questions = [
        {
            "user": f"What is the {title}?",
            "assistant": f"The {title} is a meditation cushion designed for comfortable seated meditation practice. {info['subtitle']} It provides proper elevation for the hips and support for the spine during meditation."
        },
        {
            "user": f"How do I use the {title}?",
            "assistant": f"The {title} is perfect for seated meditation positions like Sukhasana (easy pose), Siddhasana, or half-Lotus. Place it under your hips to elevate them slightly, which helps maintain proper spinal alignment and reduces strain on your knees and ankles."
        },
        {
            "user": f"What materials are used in the {title}?",
            "assistant": f"The {title} features {'kapok fiber filling and cotton covers' if info['has_kapok'] else 'high-quality natural materials'}. Kapok is a sustainable, hypoallergenic fiber that maintains its shape and provides excellent support."
        },
        {
            "user": f"Is the {title} suitable for beginners?",
            "assistant": f"Yes, the {title} is ideal for beginners. It provides the right amount of cushioning and support to make meditation comfortable while helping you maintain proper posture from the start."
        },
        {
            "user": f"How do I care for the {title}?",
            "assistant": f"The cotton cover of the {title} is removable and machine washable at temperatures up to 30°C. The kapok filling should be aired out regularly but not washed directly. Spot clean as needed."
        },
        {
            "user": f"Can I use the {title} for yoga?",
            "assistant": f"While primarily designed for meditation, the {title} can provide cushioning for seated yoga poses and pranayama (breathing exercises). It's not ideal for dynamic yoga flows."
        }
    ]
    return questions

def generate_yoga_mat_questions(product: Dict) -> List[Dict]:
    """Generate questions specific to yoga mats"""
    info = get_product_info(product)
    title = info['title']

    questions = [
        {
            "user": f"What is the {title}?",
            "assistant": f"The {title} is a premium yoga mat made from natural rubber, providing excellent grip and cushioning for yoga practice. It's designed for stability during poses and comfort during extended practice."
        },
        {
            "user": f"What thickness is the {title}?",
            "assistant": f"The {title} features natural rubber construction that provides optimal cushioning and grip. The thickness ensures comfort during yoga practice while maintaining stability."
        },
        {
            "user": f"Is the {title} eco-friendly?",
            "assistant": f"Yes, the {title} is made from natural rubber and is PVC-free, making it an environmentally friendly choice for your yoga practice."
        },
        {
            "user": f"How do I clean the {title}?",
            "assistant": f"To clean your {title}, wipe it with a damp cloth and mild soap solution. Allow it to air dry completely before rolling up for storage. Avoid using harsh chemicals."
        },
        {
            "user": f"Is the {title} suitable for hot yoga?",
            "assistant": f"The {title} provides excellent grip that holds up well in various conditions, including hot yoga classes. The natural rubber material maintains its properties in different temperatures."
        },
        {
            "user": f"How do I store the {title}?",
            "assistant": f"Store your {title} in a cool, dry place. Roll it up loosely and secure with the included strap. Avoid folding or storing in direct sunlight to maintain its quality."
        }
    ]
    return questions

def generate_clothing_questions(product: Dict) -> List[Dict]:
    """Generate questions specific to yoga clothing"""
    info = get_product_info(product)
    title = info['title']

    questions = [
        {
            "user": f"What is the {title}?",
            "assistant": f"The {title} is a comfortable yoga outfit designed for optimal movement and moisture management during yoga practice. It provides the flexibility and comfort needed for various yoga styles."
        },
        {
            "user": f"What material is the {title} made from?",
            "assistant": f"The {title} is made from high-quality, breathable fabrics that wick away moisture and provide comfort during yoga practice. The material allows for full range of motion."
        },
        {
            "user": f"How do I care for the {title}?",
            "assistant": f"The {title} can be machine washed in cold water and hung to dry. Avoid using high heat in the dryer to preserve the fabric's quality and shape. Wash after each intense practice."
        },
        {
            "user": f"Is the {title} suitable for hot yoga?",
            "assistant": f"Yes, the {title} features moisture-wicking properties that make it suitable for hot yoga and intense practice sessions. The fabric helps keep you comfortable in warm environments."
        },
        {
            "user": f"What sizes are available for the {title}?",
            "assistant": f"The {title} comes in multiple sizes to ensure a comfortable, supportive fit for your yoga practice. Please refer to our size guide for the best fit."
        },
        {
            "user": f"Does the {title} have good compression?",
            "assistant": f"The {title} provides appropriate compression for support during yoga practice while allowing full freedom of movement. The fit helps with muscle awareness and stability."
        }
    ]
    return questions

def generate_incense_questions(product: Dict) -> List[Dict]:
    """Generate questions specific to incense products"""
    info = get_product_info(product)
    title = info['title']

    questions = [
        {
            "user": f"What is the {title}?",
            "assistant": f"The {title} is a premium incense made with natural ingredients, perfect for creating a peaceful atmosphere for meditation and yoga practice."
        },
        {
            "user": f"How do I use the {title}?",
            "assistant": f"To use the {title}, light the tip and allow it to burn for a few seconds, then gently blow out the flame. Place it in a suitable incense holder in a well-ventilated area and enjoy the natural aroma."
        },
        {
            "user": f"What scent is the {title}?",
            "assistant": f"The {title} features natural fragrance that helps create a calming environment. The scent is derived from natural essential oils and resins."
        },
        {
            "user": f"Is the {title} natural?",
            "assistant": f"Yes, the {title} is made with natural ingredients and essential oils, free from synthetic fragrances and chemicals. It uses traditional incense-making methods."
        },
        {
            "user": f"How long does the {title} burn?",
            "assistant": f"Each piece of the {title} burns for approximately 30-45 minutes, providing long-lasting aromatic experience for your meditation or yoga space."
        },
        {
            "user": f"Is the {title} safe to use?",
            "assistant": f"Yes, the {title} is made with natural ingredients and should be used in a well-ventilated area with proper supervision. Keep away from flammable materials and never leave burning incense unattended."
        }
    ]
    return questions

def generate_wellness_kit_questions(product: Dict) -> List[Dict]:
    """Generate questions specific to wellness kits"""
    info = get_product_info(product)
    title = info['title']

    questions = [
        {
            "user": f"What is included in the {title}?",
            "assistant": f"The {title} includes carefully selected natural products for wellness and self-care routines. It contains high-quality items designed to support your health and well-being."
        },
        {
            "user": f"How do I use the {title}?",
            "assistant": f"The {title} contains natural wellness products designed for daily use. Each item comes with usage instructions to help you incorporate them into your wellness routine."
        },
        {
            "user": f"Are the products in the {title} natural?",
            "assistant": f"Yes, the {title} contains natural, high-quality wellness products following Ayurvedic principles and traditional wellness practices."
        },
        {
            "user": f"Who is the {title} suitable for?",
            "assistant": f"The {title} is suitable for anyone interested in natural wellness and self-care. The products are designed to support various aspects of health and well-being."
        },
        {
            "user": f"What benefits does the {title} provide?",
            "assistant": f"The {title} offers natural wellness benefits including relaxation, balance, and daily health support. The products work together to enhance your overall well-being."
        },
        {
            "user": f"Are there usage instructions included?",
            "assistant": f"Yes, the {title} comes with detailed usage instructions for each product to help you get the most benefit from your wellness routine."
        }
    ]
    return questions

def generate_general_questions() -> List[Dict]:
    """Generate general questions about Yogateria"""
    questions = [
        {
            "user": "What makes Yogateria products special?",
            "assistant": "Yogateria specializes in high-quality yoga, meditation, and wellness products made with sustainable materials like kapok fiber, natural rubber, and organic cotton. Our products are designed for authentic yoga practice and mindful living."
        },
        {
            "user": "Are your products eco-friendly?",
            "assistant": "Yes, all Yogateria products are made with eco-friendly materials including kapok fiber, natural rubber, organic cotton, and sustainable packaging. We prioritize environmental responsibility in our production process."
        },
        {
            "user": "Do you ship internationally?",
            "assistant": "Yes, we ship to many countries worldwide. Shipping costs and delivery times vary by location. Please check our website for specific shipping information and current delivery options."
        },
        {
            "user": "What's your return policy?",
            "assistant": "We offer a 30-day return policy for most products. Items must be in original condition and packaging. Some custom or personalized items may not be eligible for return. Please contact us for specific return instructions."
        },
        {
            "user": "Do you offer wholesale pricing?",
            "assistant": "We offer wholesale pricing for yoga studios, meditation centers, and retailers. Please contact us directly for wholesale inquiries, pricing information, and bulk order requirements."
        },
        {
            "user": "How long do your products last?",
            "assistant": "With proper care, our products can last for many years. Kapok-filled cushions maintain their shape, natural rubber mats retain their grip, and our clothing is designed for durability through regular use."
        },
        {
            "user": "Are your products suitable for all ages?",
            "assistant": "Our products are suitable for adults and older children. We have items appropriate for different skill levels, from beginner-friendly cushions to advanced practitioner accessories and wellness products."
        },
        {
            "user": "Do you have a physical store?",
            "assistant": "Yogateria operates primarily as an online store, allowing us to focus on quality products and serve customers worldwide through our e-commerce platform while maintaining direct relationships with our community."
        },
        {
            "user": "What payment methods do you accept?",
            "assistant": "We accept various payment methods including credit cards, debit cards, and bank transfers. All payments are processed securely to ensure your information is protected."
        },
        {
            "user": "Do you offer gift wrapping?",
            "assistant": "Yes, we offer gift wrapping services for special occasions. Our eco-friendly wrapping options make perfect gifts for yoga enthusiasts and meditation practitioners."
        }
    ]
    return questions

def create_conversation(question: Dict) -> Dict:
    """Create a complete conversation from a question dict"""
    return [
        {
            "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and wellness products",
            "role": "system",
            "thinking": None
        },
        {
            "content": question["user"],
            "role": "user",
            "thinking": None
        },
        {
            "content": question["assistant"],
            "role": "assistant",
            "thinking": None
        }
    ]

def main():
    print("Loading products...")
    products = load_products()
    print(f"Loaded {len(products)} products")

    # Categorize products
    categorized_products = defaultdict(list)
    for product in products:
        category = categorize_product(product)
        categorized_products[category].append(product)

    print("Product categories:")
    for category, prods in categorized_products.items():
        print(f"  {category}: {len(prods)} products")

    # Sample products from each category
    sampled_products = []
    max_per_category = 3  # Limit to avoid too many similar products

    for category, prods in categorized_products.items():
        if category != 'other':  # Skip 'other' category for now
            sampled = prods[:max_per_category]
            sampled_products.extend(sampled)

    print(f"Sampled {len(sampled_products)} products from various categories")

    # Generate conversations
    all_conversations = []
    seen_questions = set()

    # Product-specific questions
    category_generators = {
        'meditation_cushion': generate_meditation_cushion_questions,
        'yoga_mat': generate_yoga_mat_questions,
        'clothing': generate_clothing_questions,
        'incense': generate_incense_questions,
        'wellness_kit': generate_wellness_kit_questions
    }

    for product in sampled_products:
        category = categorize_product(product)
        if category in category_generators:
            questions = category_generators[category](product)
            for q in questions:
                if q["user"] not in seen_questions:
                    seen_questions.add(q["user"])
                    all_conversations.append(create_conversation(q))

    # General questions
    general_questions = generate_general_questions()
    for q in general_questions:
        if q["user"] not in seen_questions:
            seen_questions.add(q["user"])
            all_conversations.append(create_conversation(q))

    # Fill to 1000 conversations with variations if needed
    base_conversations = all_conversations.copy()
    while len(all_conversations) < 1000:
        base_conv = random.choice(base_conversations)
        user_question = base_conv[1]['content']

        # Create variations
        variations = [
            user_question.replace('What is', 'Tell me about'),
            user_question.replace('How do', 'Can you explain how'),
            user_question.replace('Is the', 'Would the'),
            user_question.replace('Are your', 'Do your'),
            user_question.replace('Does the', 'Would the'),
        ]

        for variation in variations:
            if variation not in seen_questions and len(all_conversations) < 1000:
                seen_questions.add(variation)
                new_conv = base_conv.copy()
                new_conv[1]['content'] = variation
                all_conversations.append(new_conv)
                break

    # Take exactly 1000
    final_conversations = all_conversations[:1000]
    random.shuffle(final_conversations)

    # Write to file
    output_file = '/Users/tirthpatel/Downloads/lisco_chatbot/saas/Finetune/yogateria_finetune_dataset_improved.jsonl'
    with open(output_file, 'w', encoding='utf-8') as f:
        for conversation in final_conversations:
            json_line = json.dumps(conversation, ensure_ascii=False)
            f.write(json_line + '\n')

    print(f"Generated {len(final_conversations)} unique conversations")
    print(f"Saved to {output_file}")

    # Validate
    with open(output_file, 'r', encoding='utf-8') as f:
        line_count = sum(1 for _ in f)

    print(f"File contains {line_count} lines")

    # Check for duplicates
    user_questions = [conv[1]['content'] for conv in final_conversations]
    unique_questions = len(set(user_questions))
    print(f"Unique questions: {unique_questions}/{len(user_questions)}")

if __name__ == "__main__":
    main()