from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_db
import models
import schemas

router = APIRouter()

# Вспомогательные функции
def calculate_nutrition(ingredients_data: List[schemas.RecipeIngredientCreate], db: Session):
    """Рассчитывает КБЖУ рецепта на основе ингредиентов"""
    total_calories = 0
    total_protein = 0
    total_fat = 0
    total_carbs = 0
    
    for item in ingredients_data:
        ingredient = db.get(models.Ingredient, item.ingredient_id)
        if not ingredient:
            continue
            
        # Конвертируем количество в граммы для расчета
        quantity_in_grams = convert_to_grams(item.quantity, item.unit)
        
        # Рассчитываем нутриенты
        total_calories += (ingredient.calories_per_100g * quantity_in_grams / 100)
        total_protein += (ingredient.protein_per_100g * quantity_in_grams / 100)
        total_fat += (ingredient.fat_per_100g * quantity_in_grams / 100)
        total_carbs += (ingredient.carbs_per_100g * quantity_in_grams / 100)
    
    return {
        "calories": round(total_calories, 1),
        "protein": round(total_protein, 1),
        "fat": round(total_fat, 1),
        "carbs": round(total_carbs, 1)
    }

def convert_to_grams(quantity: float, unit: str) -> float:
    """Конвертирует различные единицы измерения в граммы"""
    conversion_rates = {
        "г": 1,
        "мл": 1,  # Для воды и большинства жидкостей 1мл = 1г
        "кг": 1000,
        "л": 1000,
        "ч.л.": 5,  # Примерно 5г
        "ст.л.": 15,  # Примерно 15г
        "шт": 100,  # Условно, средний продукт ~100г
        "стакан": 200,  # Примерно 200г
    }
    
    return quantity * conversion_rates.get(unit, 1)

# Эндпоинты для рецептов
@router.get("/", response_model=List[schemas.Recipe])
async def get_recipes(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = Query(None, description="Поиск по названию"),
    db: Session = Depends(get_db)
):
    query = select(models.Recipe)
    if search:
        query = query.where(models.Recipe.title.contains(search))
    query = query.offset(skip).limit(limit)
    
    result = db.execute(query)
    recipes = result.scalars().all()
    
    return recipes

@router.get("/{recipe_id}", response_model=schemas.Recipe)
async def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.get(models.Recipe, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe

@router.post("/", response_model=schemas.Recipe)
async def create_recipe(recipe: schemas.RecipeCreate, db: Session = Depends(get_db)):
    # Для MVP используем user_id = 1 (тестовый пользователь)
    nutrition = calculate_nutrition(recipe.ingredients, db)
    
    # Создаем рецепт
    db_recipe = models.Recipe(
        **recipe.model_dump(exclude={"ingredients"}),
        **nutrition,
        user_id=1
    )
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)
    
    # Добавляем связи с ингредиентами
    for ingredient_data in recipe.ingredients:
        # Получаем ингредиент
        ingredient = db.get(models.Ingredient, ingredient_data.ingredient_id)
        if ingredient:
            # Используем SQLAlchemy для добавления связи
            from sqlalchemy import insert
            stmt = insert(models.recipe_ingredient).values(
                recipe_id=db_recipe.id,
                ingredient_id=ingredient.id,
                quantity=ingredient_data.quantity,
                unit=ingredient_data.unit
            )
            db.execute(stmt)
    
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@router.put("/{recipe_id}", response_model=schemas.Recipe)
async def update_recipe(
    recipe_id: int,
    recipe_update: schemas.RecipeCreate,
    db: Session = Depends(get_db)
):
    db_recipe = db.get(models.Recipe, recipe_id)
    if not db_recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Обновляем данные рецепта
    for field, value in recipe_update.model_dump(exclude={"ingredients"}).items():
        setattr(db_recipe, field, value)
    
    # Пересчитываем нутриенты
    nutrition = calculate_nutrition(recipe_update.ingredients, db)
    for field, value in nutrition.items():
        setattr(db_recipe, field, value)
    
    # Обновляем ингредиенты
    # Удаляем старые связи
    from sqlalchemy import delete
    stmt = delete(models.recipe_ingredient).where(
        models.recipe_ingredient.c.recipe_id == recipe_id
    )
    db.execute(stmt)
    
    # Добавляем новые связи
    for ingredient_data in recipe_update.ingredients:
        ingredient = db.get(models.Ingredient, ingredient_data.ingredient_id)
        if ingredient:
            stmt = insert(models.recipe_ingredient).values(
                recipe_id=recipe_id,
                ingredient_id=ingredient.id,
                quantity=ingredient_data.quantity,
                unit=ingredient_data.unit
            )
            db.execute(stmt)
    
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@router.delete("/{recipe_id}")
async def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.get(models.Recipe, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Удаляем связи с ингредиентами
    from sqlalchemy import delete
    stmt = delete(models.recipe_ingredient).where(
        models.recipe_ingredient.c.recipe_id == recipe_id
    )
    db.execute(stmt)
    
    db.delete(recipe)
    db.commit()
    
    return {"message": "Recipe deleted successfully"}

# Эндпоинты для ингредиентов
@router.get("/ingredients/", response_model=List[schemas.Ingredient])
async def get_ingredients(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = select(models.Ingredient)
    if category:
        query = query.where(models.Ingredient.category == category)
    query = query.offset(skip).limit(limit)
    
    result = db.execute(query)
    ingredients = result.scalars().all()
    return ingredients

@router.post("/ingredients/", response_model=schemas.Ingredient)
async def create_ingredient(
    ingredient: schemas.IngredientCreate,
    db: Session = Depends(get_db)
):
    db_ingredient = models.Ingredient(**ingredient.model_dump())
    db.add(db_ingredient)
    db.commit()
    db.refresh(db_ingredient)
    return db_ingredient