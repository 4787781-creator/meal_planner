from typing import List
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_db
import models
import schemas

router = APIRouter()

@router.get("/", response_model=List[schemas.MealPlan])
async def get_meal_plans(
    start_date: date = Query(default_factory=date.today),
    end_date: date = Query(default_factory=lambda: date.today() + timedelta(days=7)),
    db: Session = Depends(get_db)
):
    # Для MVP используем user_id = 1
    query = select(models.MealPlan).where(
        models.MealPlan.user_id == 1,
        models.MealPlan.date >= start_date,
        models.MealPlan.date <= end_date
    ).order_by(models.MealPlan.date, models.MealPlan.meal_type)
    
    result = db.execute(query)
    meal_plans = result.scalars().all()
    return meal_plans

@router.post("/", response_model=schemas.MealPlan)
async def create_meal_plan(
    meal_plan: schemas.MealPlanCreate,
    db: Session = Depends(get_db)
):
    # Проверяем существует ли рецепт
    recipe = db.get(models.Recipe, meal_plan.recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Для MVP используем user_id = 1
    db_meal_plan = models.MealPlan(
        **meal_plan.model_dump(),
        user_id=1
    )
    db.add(db_meal_plan)
    db.commit()
    db.refresh(db_meal_plan)
    return db_meal_plan

@router.put("/{plan_id}", response_model=schemas.MealPlan)
async def update_meal_plan(
    plan_id: int,
    meal_plan: schemas.MealPlanCreate,
    db: Session = Depends(get_db)
):
    db_meal_plan = db.get(models.MealPlan, plan_id)
    if not db_meal_plan:
        raise HTTPException(status_code=404, detail="Meal plan not found")
    
    # Проверяем существует ли новый рецепт
    recipe = db.get(models.Recipe, meal_plan.recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Обновляем данные
    for field, value in meal_plan.model_dump().items():
        setattr(db_meal_plan, field, value)
    
    db.commit()
    db.refresh(db_meal_plan)
    return db_meal_plan

@router.delete("/{plan_id}")
async def delete_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    meal_plan = db.get(models.MealPlan, plan_id)
    if not meal_plan:
        raise HTTPException(status_code=404, detail="Meal plan not found")
    
    db.delete(meal_plan)
    db.commit()
    return {"message": "Meal plan deleted successfully"}

@router.get("/shopping-list/", response_model=schemas.ShoppingListResponse)
async def get_shopping_list(
    start_date: date = Query(default_factory=date.today),
    end_date: date = Query(default_factory=lambda: date.today() + timedelta(days=7)),
    db: Session = Depends(get_db)
):
    # Получаем планы питания за период
    query = select(models.MealPlan).where(
        models.MealPlan.user_id == 1,
        models.MealPlan.date >= start_date,
        models.MealPlan.date <= end_date
    )
    result = db.execute(query)
    meal_plans = result.scalars().all()
    
    # Собираем ингредиенты
    shopping_dict = {}
    
    for plan in meal_plans:
        recipe = db.get(models.Recipe, plan.recipe_id)
        if not recipe:
            continue
            
        # Получаем ингредиенты рецепта
        from sqlalchemy import select
        stmt = select(
            models.Ingredient,
            models.recipe_ingredient.c.quantity,
            models.recipe_ingredient.c.unit
        ).join(
            models.recipe_ingredient,
            models.Ingredient.id == models.recipe_ingredient.c.ingredient_id
        ).where(
            models.recipe_ingredient.c.recipe_id == recipe.id
        )
        
        result = db.execute(stmt)
        ingredients = result.all()
        
        # Учитываем количество порций
        multiplier = plan.servings / recipe.servings if recipe.servings > 0 else 1
        
        for ingredient, quantity, unit in ingredients:
            key = f"{ingredient.name}_{unit}"
            if key not in shopping_dict:
                shopping_dict[key] = {
                    "ingredient_name": ingredient.name,
                    "category": ingredient.category,
                    "total_quantity": 0,
                    "unit": unit
                }
            shopping_dict[key]["total_quantity"] += quantity * multiplier
    
    # Группируем по категориям
    items_by_category = {}
    for item in shopping_dict.values():
        category = item["category"]
        if category not in items_by_category:
            items_by_category[category] = []
        items_by_category[category].append(schemas.ShoppingListItem(**item))
    
    return schemas.ShoppingListResponse(
        items_by_category=items_by_category,
        total_items=len(shopping_dict)
    )