#!/usr/bin/env python3
import json
import random
import uuid
from typing import List, Dict, Any

def load_products(file_path: str) -> List[Dict]:
    """Load products from the JSON file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['products']

def generate_product_questions(product: Dict) -> List[Dict]:
    """Generate diverse questions and responses for a single product"""
    conversations = []
    title = product['title']
    description = product.get('description', '')
    subtitle = product.get('subtitle', '')

    # Extract key information
    is_meditation_cushion = 'zafu' in title.lower() or 'meditation' in description.lower()
    is_yoga_mat = 'tapete' in title.lower() or 'yoga' in description.lower()
    is_floor_cushion = 'zabuton' in title.lower() or 'plana' in description.lower()

    # Material information
    materials = []
    if 'fibra de paina' in description.lower():
        materials.append('kapok fiber')
    if 'algodão' in description.lower():
        materials.append('cotton')
    if 'borracha natural' in description.lower():
        materials.append('natural rubber')

    # Color/design options
    colors = []
    designs = []
    if 'options' in product:
        for option in product['options']:
            if option['title'] == 'Design':
                for value in option['values']:
                    design_info = value['value'].split(' / ')
                    if len(design_info) == 2:
                        designs.append(design_info[0])
                        colors.append(design_info[1])

    # Question templates
    question_templates = [
        # General information
        {
            "user": f"What is the {title}?",
            "assistant": f"The {title} is {subtitle}. {description[:200]}..."
        },
        {
            "user": f"Can you tell me about the {title}?",
            "assistant": f"Certainly! The {title} {subtitle.lower()}. It's designed with {', '.join(materials) if materials else 'high-quality materials'} and offers excellent comfort for yoga and meditation practices."
        },

        # Material and quality
        {
            "user": f"What materials are used in the {title}?",
            "assistant": f"The {title} is made with premium materials including {', '.join(materials) if materials else 'natural fibers'}. The construction ensures durability and comfort for long-term use."
        },
        {
            "user": f"Is the {title} eco-friendly?",
            "assistant": f"Yes, the {title} uses sustainable materials like kapok fiber and natural rubber, making it an eco-friendly choice for your yoga and meditation practice."
        },

        # Usage and benefits
        {
            "user": f"What are the benefits of using the {title}?",
            "assistant": f"The {title} provides excellent support and comfort for meditation and yoga. It helps align your posture, reduces joint strain, and creates a stable foundation for your practice."
        },
        {
            "user": f"How do I use the {title}?",
            "assistant": f"You can use the {title} for meditation in seated positions like Sukhasana or Lotus pose. It elevates your hips for better spinal alignment and comfort during extended meditation sessions."
        },

        # Colors and designs
        {
            "user": f"What colors are available for the {title}?",
            "assistant": f"The {title} comes in beautiful colors including {', '.join(colors[:5]) if colors else 'various elegant colors'} inspired by traditional Indian designs."
        },
        {
            "user": f"What designs does the {title} have?",
            "assistant": f"The {title} features stunning designs like {', '.join(designs[:5]) if designs else 'traditional patterns'} that add aesthetic beauty to your meditation space."
        },

        # Care and maintenance
        {
            "user": f"How do I care for the {title}?",
            "assistant": f"To care for your {title}, you can remove the cotton cover and wash it at 30°C or less. The kapok filling is naturally antimicrobial and maintains its shape over time."
        },
        {
            "user": f"Is the {title} machine washable?",
            "assistant": f"The cover of the {title} is removable and can be machine washed at temperatures up to 30°C. Avoid washing the kapok filling directly."
        },

        # Specific use cases
        {
            "user": f"Can I use the {title} for yoga?",
            "assistant": f"Yes, the {title} is perfect for yoga practice, providing cushioning and support during seated poses and meditation."
        },
        {
            "user": f"Is the {title} good for beginners?",
            "assistant": f"Absolutely! The {title} is ideal for beginners as it provides comfortable support and helps maintain proper posture during meditation and yoga."
        },

        # Size and portability
        {
            "user": f"Is the {title} portable?",
            "assistant": f"Yes, the {title} comes with a carrying handle, making it easy to transport for meditation sessions anywhere."
        },
        {
            "user": f"What size is the {title}?",
            "assistant": f"The {title} has a comfortable size suitable for most adults, providing ample support while remaining compact and portable."
        }
    ]

    # Generate conversations from templates
    for template in question_templates:
        conversation = [
            {
                "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
                "role": "system",
                "thinking": None
            },
            {
                "content": template["user"],
                "role": "user",
                "thinking": None
            },
            {
                "content": template["assistant"],
                "role": "assistant",
                "thinking": None
            }
        ]
        conversations.append(conversation)

    return conversations

def generate_comparison_questions(products: List[Dict]) -> List[Dict]:
    """Generate comparison questions between products"""
    conversations = []

    # Get different product types
    zafu_products = [p for p in products if 'zafu' in p['title'].lower()]
    zabuton_products = [p for p in products if 'zabuton' in p['title'].lower()]
    mat_products = [p for p in products if 'tapete' in p['title'].lower()]

    comparison_templates = [
        {
            "user": "What's the difference between a Zafu and a Zabuton?",
            "assistant": "A Zafu is a meditation cushion that elevates your hips for seated meditation, while a Zabuton is a floor cushion that goes under the Zafu to provide additional comfort and cushioning for your knees and ankles."
        },
        {
            "user": "Which is better for meditation: Zafu or yoga mat?",
            "assistant": "For seated meditation, a Zafu cushion is ideal as it elevates and supports your hips. A yoga mat is better for floor exercises and dynamic yoga poses. Many people use both together."
        },
        {
            "user": "Can I use a Zabuton without a Zafu?",
            "assistant": "Yes, you can use a Zabuton alone for floor sitting or as additional cushioning. However, combining it with a Zafu provides the most comfortable meditation experience."
        },
        {
            "user": "What's the best setup for home meditation?",
            "assistant": "For optimal home meditation, we recommend using a Zabuton floor cushion topped with a Zafu meditation cushion. This combination provides excellent support for extended meditation sessions."
        },
        {
            "user": "Are your yoga mats good for meditation?",
            "assistant": "Our Ecopro yoga mats provide good cushioning for meditation, especially the thicker 1.3mm natural rubber mats. However, for dedicated meditation practice, we recommend our specialized Zafu and Zabuton cushions."
        }
    ]

    for template in comparison_templates:
        conversation = [
            {
                "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
                "role": "system",
                "thinking": None
            },
            {
                "content": template["user"],
                "role": "user",
                "thinking": None
            },
            {
                "content": template["assistant"],
                "role": "assistant",
                "thinking": None
            }
        ]
        conversations.append(conversation)

    return conversations

def generate_recommendation_questions(products: List[Dict]) -> List[Dict]:
    """Generate recommendation questions"""
    conversations = []

    recommendation_templates = [
        {
            "user": "I'm new to meditation. What should I buy?",
            "assistant": "For beginners, I recommend starting with our Zafu Maharaja meditation cushion. It provides excellent support and comfort for seated meditation. The kapok filling is naturally supportive and helps maintain proper posture."
        },
        {
            "user": "What do you recommend for daily meditation practice?",
            "assistant": "For daily meditation, we recommend our complete setup: a Zabuton floor cushion with a Zafu meditation cushion on top. This provides optimal comfort and support for extended meditation sessions."
        },
        {
            "user": "I have back pain. Which cushion would help?",
            "assistant": "If you have back pain, our Zafu Maharaja cushion can help by properly aligning your spine and reducing strain on your lower back. The elevated seating position promotes better posture during meditation."
        },
        {
            "user": "What's good for yoga and meditation?",
            "assistant": "For both yoga and meditation, we recommend our Ecopro yoga mat combined with a Zafu cushion. The mat provides cushioning for yoga poses, while the Zafu offers support for seated meditation."
        },
        {
            "user": "I travel a lot. What portable meditation gear do you have?",
            "assistant": "Our Zafu Maharaja cushions are highly portable with carrying handles, making them perfect for travel. The compact design and lightweight kapok filling make them easy to transport anywhere."
        },
        {
            "user": "What's the best cushion for cross-legged sitting?",
            "assistant": "Our Zafu Maharaja is specifically designed for cross-legged meditation positions. The rounded shape and kapok filling provide optimal support for Lotus pose, half-Lotus, and easy pose (Sukhasana)."
        }
    ]

    for template in recommendation_templates:
        conversation = [
            {
                "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
                "role": "system",
                "thinking": None
            },
            {
                "content": template["user"],
                "role": "user",
                "thinking": None
            },
            {
                "content": template["assistant"],
                "role": "assistant",
                "thinking": None
            }
        ]
        conversations.append(conversation)

    return conversations

def generate_general_questions() -> List[Dict]:
    """Generate general questions about the store and products"""
    conversations = []

    general_templates = [
        {
            "user": "What makes Yogateria products special?",
            "assistant": "Yogateria specializes in high-quality yoga and meditation products made with sustainable materials like kapok fiber and natural rubber. Our products are designed for comfort, durability, and authentic yoga practice."
        },
        {
            "user": "Are your products eco-friendly?",
            "assistant": "Yes, all Yogateria products are made with eco-friendly materials. We use kapok fiber, organic cotton, and natural rubber - all sustainable and biodegradable materials that are better for you and the planet."
        },
        {
            "user": "Do you ship internationally?",
            "assistant": "Yes, we ship to many countries worldwide. Shipping costs and delivery times vary by location. Please check our website for specific shipping information to your country."
        },
        {
            "user": "What's the return policy?",
            "assistant": "We offer a 30-day return policy for most products. Items must be in original condition and packaging. Some custom or personalized items may not be eligible for return."
        },
        {
            "user": "Do you offer customization?",
            "assistant": "Currently, we offer our products in beautiful pre-designed collections. However, we carefully select designs that cater to different tastes and meditation spaces."
        },
        {
            "user": "How long do your products last?",
            "assistant": "With proper care, our products can last for many years. The kapok fiber filling maintains its shape and support, while the cotton covers can be washed and refreshed as needed."
        },
        {
            "user": "Are your products suitable for all ages?",
            "assistant": "Our products are suitable for adults and older children. The cushions provide comfortable support for people of various sizes and flexibility levels."
        },
        {
            "user": "Do you have wholesale pricing?",
            "assistant": "We offer wholesale pricing for yoga studios, meditation centers, and retailers. Please contact us directly for wholesale inquiries and pricing."
        }
    ]

    for template in general_templates:
        conversation = [
            {
                "content": "reasoning language: English\n\nYou are an intelligent assistant that can answer customer service queries about Yogateria yoga and meditation products",
                "role": "system",
                "thinking": None
            },
            {
                "content": template["user"],
                "role": "user",
                "thinking": None
            },
            {
                "content": template["assistant"],
                "role": "assistant",
                "thinking": None
            }
        ]
        conversations.append(conversation)

    return conversations

def main():
    # Load products
    products = load_products('/Users/tirthpatel/Downloads/lisco_chatbot/saas/yogateria_products.json')

    # Sample a subset of products to avoid too much repetition
    sampled_products = random.sample(products, min(50, len(products)))

    all_conversations = []

    # Generate conversations for individual products
    for product in sampled_products:
        product_conversations = generate_product_questions(product)
        all_conversations.extend(product_conversations)

    # Generate comparison questions
    comparison_conversations = generate_comparison_questions(products)
    all_conversations.extend(comparison_conversations)

    # Generate recommendation questions
    recommendation_conversations = generate_recommendation_questions(products)
    all_conversations.extend(recommendation_conversations)

    # Generate general questions
    general_conversations = generate_general_questions()
    all_conversations.extend(general_conversations)

    # If we don't have enough, duplicate and vary some conversations
    while len(all_conversations) < 1000:
        # Take random conversations and slightly modify them
        base_conversation = random.choice(all_conversations[:100])  # Use first 100 as base
        modified_conversation = base_conversation.copy()

        # Slightly modify the user question
        user_content = modified_conversation[1]['content']
        variations = [
            user_content.replace('the', 'your'),
            user_content.replace('Can you', 'Could you'),
            user_content.replace('What', 'Tell me what'),
            user_content.replace('How', 'Can you explain how'),
            user_content.replace('Is', 'Would'),
        ]

        if variations:
            modified_conversation[1]['content'] = random.choice(variations)

        all_conversations.append(modified_conversation)

    # Shuffle to mix different types of conversations
    random.shuffle(all_conversations)

    # Take exactly 1000 conversations
    final_conversations = all_conversations[:1000]

    # Write to JSONL file
    with open('/Users/tirthpatel/Downloads/lisco_chatbot/saas/yogateria_finetune_dataset.jsonl', 'w', encoding='utf-8') as f:
        for conversation in final_conversations:
            json_line = json.dumps(conversation, ensure_ascii=False)
            f.write(json_line + '\n')

    print(f"Generated {len(final_conversations)} conversations in yogateria_finetune_dataset.jsonl")

if __name__ == "__main__":
    main()