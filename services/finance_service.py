# services/finance_service.py
from typing import List, Dict

def calculate_recipe_financials(ingredients_data: List[Dict], target_food_cost_pct: float = 30.0):
    """
    Pénzügyi mutatók kalkulációja:
    - Önköltség (COGS)
    - Javasolt nettó eladási ár
    - Bruttó fedezet (Margin)
    """
    total_cost = sum(item["mennyiseg"] * item["egysegar"] for item in ingredients_data)
    
    # Biztonsági minimum osztó a nullával való osztás ellen
    ratio = max(target_food_cost_pct, 5.0) / 100.0
    suggested_price = total_cost / ratio
    margin = suggested_price - total_cost
    
    return {
        "total_cost": round(total_cost, 2),
        "suggested_price": round(suggested_price, 2),
        "margin_value": round(margin, 2),
        "target_food_cost_pct": target_food_cost_pct
    }