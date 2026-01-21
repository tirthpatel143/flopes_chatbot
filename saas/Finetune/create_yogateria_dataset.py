import json
import random
from collections import defaultdict

def load_products():
    """Load products from JSON file"""
    with open('../yogateria_products.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['products']

def get_product_design_options(product):
    """Extract design/color options from product"""
    if 'options' in product and product['options']:
        for option in product['options']:
            if option['title'].lower() == 'design':
                return [value['value'] for value in option['values']]
    return []

def is_meditation_product(product):
    """Check if product is suitable for meditation"""
    title_lower = product['title'].lower()
    desc_lower = product.get('description', '').lower() if product.get('description') else ''

    meditation_keywords = [
        'meditation', 'meditar', 'zafu', 'bolster', 'cushion', 'almofada',
        'pranayama', 'zazen', 'seated', 'sentado', 'yoga', 'posture', 'postura'
    ]

    return any(keyword in title_lower or keyword in desc_lower for keyword in meditation_keywords)

def is_eco_friendly(product):
    """Check if product mentions eco-friendly materials"""
    desc_lower = product.get('description', '').lower() if product.get('description') else ''

    eco_keywords = [
        'kapok', 'paina', 'sustainable', 'sustentável', 'natural', 'orgânico',
        'organic', 'eco-friendly', 'ecológico', 'vegan', 'vegano', 'biodegradable'
    ]

    return any(keyword in desc_lower for keyword in eco_keywords)

def generate_questions_for_product(product, product_index):
    """Generate multiple unique questions for a single product"""
    questions = []
    title = product['title']
    description = product.get('description', '')
    subtitle = product.get('subtitle', '')
    designs = get_product_design_options(product)
    origin_country = product.get('origin_country', 'BR')

    # Basic information questions
    questions.append({
        'question': f"What is the {title}?",
        'answer': f"The {title} is {subtitle}. {description[:200] if description else ''}..." if subtitle else f"The {title} is a yoga and meditation product. {description[:200] if description else ''}..."
    })

    questions.append({
        'question': f"Can you tell me about the {title}?",
        'answer': f"Certainly! The {title} {subtitle.lower() if subtitle else 'is designed for yoga and meditation'}. {description[:300] if description else ''}..."
    })

    # Design/color questions
    if designs:
        questions.append({
            'question': f"What designs are available for the {title}?",
            'answer': f"The {title} comes in these designs: {', '.join(designs)}."
        })

        # Specific design questions
        for design in designs[:3]:  # Limit to first 3 to avoid too many
            questions.append({
                'question': f"Is the {title} available in {design}?",
                'answer': f"Yes, the {title} is available in {design} design."
            })

    # Usage questions
    if is_meditation_product(product):
        questions.append({
            'question': f"How do I use the {title}?",
            'answer': f"You can use the {title} for meditation in seated positions like Sukhasana or Lotus pose. It elevates your hips for better spinal alignment and comfort during extended meditation sessions."
        })

        questions.append({
            'question': f"Is the {title} good for beginners?",
            'answer': f"Absolutely! The {title} is ideal for beginners as it provides comfortable support and helps maintain proper posture during meditation and yoga."
        })

    # Care and maintenance
    questions.append({
        'question': f"Is the {title} machine washable?",
        'answer': f"The cover of the {title} is removable and can be machine washed at temperatures up to 30°C. Avoid washing the kapok filling directly."
    })

    # Eco-friendly questions
    if is_eco_friendly(product):
        questions.append({
            'question': f"Is the {title} eco-friendly?",
            'answer': f"Yes, the {title} uses sustainable materials like kapok fiber and natural rubber, making it an eco-friendly choice for your yoga and meditation practice."
        })

    # Size and portability
    questions.append({
        'question': f"What size is the {title}?",
        'answer': f"The {title} has a comfortable size suitable for most adults, providing ample support while remaining compact and portable."
    })

    # Origin questions
    if origin_country:
        questions.append({
            'question': f"Where is the {title} made?",
            'answer': f"The {title} is made in {origin_country}."
        })

    # Benefits questions
    questions.append({
        'question': f"What are the benefits of using the {title}?",
        'answer': f"The {title} provides excellent support and comfort for meditation and yoga. It helps align your posture, reduces joint strain, and creates a stable foundation for your practice."
    })

    # Age suitability
    questions.append({
        'question': f"Are your products suitable for all ages?",
        'answer': f"Our products are suitable for adults and older children. The cushions provide comfortable support for people of various sizes and flexibility levels."
    })

    # Yoga compatibility
    questions.append({
        'question': f"Can I use the {title} for yoga?",
        'answer': f"Yes, the {title} is perfect for yoga practice, providing cushioning and support during seated poses and meditation."
    })

    return questions

def create_finetune_dataset(products, target_count=2000):
    """Create finetune dataset with unique questions"""
    all_qa_pairs = []
    seen_questions = set()

    # Generate questions for each product multiple times with variations
    for product_idx, product in enumerate(products):
        questions = generate_questions_for_product(product, product_idx)

        for qa in questions:
            question_key = qa['question'].lower().strip()
            if question_key not in seen_questions:
                seen_questions.add(question_key)
                all_qa_pairs.append(qa)

        # If we need more questions, generate variations
        if len(all_qa_pairs) < target_count:
            # Generate follow-up questions
            title = product['title']

            # More specific questions about materials and construction
            if product.get('description') and 'kapok' in product.get('description', '').lower():
                qa = {
                    'question': f"What is the {title} made of?",
                    'answer': f"The {title} is filled with kapok fiber, which is 100% natural, sustainable, and provides excellent comfort and support for meditation and yoga."
                }
                question_key = qa['question'].lower().strip()
                if question_key not in seen_questions:
                    seen_questions.add(question_key)
                    all_qa_pairs.append(qa)

            # Questions about portability
            qa = {
                'question': f"Is the {title} portable?",
                'answer': f"Yes, the {title} is portable and lightweight, making it easy to carry for meditation sessions anywhere."
            }
            question_key = qa['question'].lower().strip()
            if question_key not in seen_questions:
                seen_questions.add(question_key)
                all_qa_pairs.append(qa)

    # If we still need more questions, create cross-product questions
    while len(all_qa_pairs) < target_count:
        # General questions about the store
        general_questions = [
            {
                'question': "Do you have eco-friendly yoga products?",
                'answer': "Yes, we offer many eco-friendly yoga and meditation products made with sustainable materials like kapok fiber, natural rubber, and organic cotton."
            },
            {
                'question': "What materials do you use in your products?",
                'answer': "Our products use high-quality, sustainable materials including kapok fiber, natural rubber, organic cotton, and other eco-friendly materials."
            },
            {
                'question': "Are your meditation cushions good for all body types?",
                'answer': "Yes, our meditation cushions are designed to provide comfortable support for people of various sizes, weights, and flexibility levels."
            },
            {
                'question': "How do I care for my yoga products?",
                'answer': "Most of our products have removable covers that can be machine washed at low temperatures. Avoid washing the fillings directly and air dry when possible."
            },
            {
                'question': "Do you ship internationally?",
                'answer': "We ship to many countries worldwide. Shipping availability depends on your location and local customs regulations."
            }
        ]

        for qa in general_questions:
            question_key = qa['question'].lower().strip()
            if question_key not in seen_questions and len(all_qa_pairs) < target_count:
                seen_questions.add(question_key)
                all_qa_pairs.append(qa)

        # If we've exhausted general questions, create product comparison questions
        if len(all_qa_pairs) < target_count and len(products) >= 2:
            for i in range(min(10, len(products) - 1)):  # Limit comparisons
                if len(all_qa_pairs) >= target_count:
                    break

                prod1 = random.choice(products)
                prod2 = random.choice(products)
                if prod1['id'] != prod2['id']:
                    qa = {
                        'question': f"What's the difference between {prod1['title']} and {prod2['title']}?",
                        'answer': f"The {prod1['title']} and {prod2['title']} are both designed for yoga and meditation but serve different purposes. The {prod1['title']} {prod1.get('subtitle', '').lower()} while the {prod2['title']} {prod2.get('subtitle', '').lower()}."
                    }
                    question_key = qa['question'].lower().strip()
                    if question_key not in seen_questions:
                        seen_questions.add(question_key)
                        all_qa_pairs.append(qa)

    # Shuffle the questions to ensure variety
    random.shuffle(all_qa_pairs)

    # Trim to target count
    all_qa_pairs = all_qa_pairs[:target_count]

    return all_qa_pairs

def create_jsonl_entry(qa_pair):
    """Create a JSONL entry in the required format"""
    system_message = {
        "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
        "role": "system",
        "thinking": None
    }

    user_message = {
        "content": qa_pair['question'],
        "role": "user",
        "thinking": None
    }

    assistant_message = {
        "content": qa_pair['answer'],
        "role": "assistant",
        "thinking": None
    }

    return [system_message, user_message, assistant_message]

def main():
    print("Loading products...")
    products = load_products()
    print(f"Loaded {len(products)} products")

    print("Generating questions...")
    qa_pairs = create_finetune_dataset(products, target_count=2000)
    print(f"Generated {len(qa_pairs)} unique questions")

    print("Creating JSONL file...")
    with open('yogateria_finetune_dataset_v2.jsonl', 'w', encoding='utf-8') as f:
        for qa_pair in qa_pairs:
            entry = create_jsonl_entry(qa_pair)
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')

    print("Dataset created successfully!")
    print(f"Total entries: {len(qa_pairs)}")

if __name__ == "__main__":
    main()