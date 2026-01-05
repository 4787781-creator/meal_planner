from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List
from datetime import date, datetime

# Базовые схемы
class UserBase(BaseModel):
    email: EmailStr
    username: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# Рецепты
class RecipeIngredientBase(BaseModel):
    ingredient_id: int
    quantity: float
    unit: str  # г, мл, шт, ч.л., ст.л.

class RecipeIngredientCreate(RecipeIngredientBase):
    pass

class RecipeIngredient(RecipeIngredientBase):
    ingredient_name: str
    category: str
    
    model_config = ConfigDict(from_attributes=True)

class RecipeBase(BaseModel):
    title: str
    description: Optional[str] = None
    instructions: str
    prep_time: Optional[int] = None
    cook_time: Optional[int] = None
    servings: int = 1

class RecipeCreate(RecipeBase):
    ingredients: List[RecipeIngredientCreate]

class Recipe(RecipeBase):
    id: int
    calories: float
    protein: float
    fat: float
    carbs: float
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    ingredients: List[RecipeIngredient]
    
    model_config = ConfigDict(from_attributes=True)

# Ингредиенты
class IngredientBase(BaseModel):
    name: str
    category: str
    calories_per_100g: float = 0
    protein_per_100g: float = 0
    fat_per_100g: float = 0
    carbs_per_100g: float = 0
    default_unit: str = "г"

class IngredientCreate(IngredientBase):
    pass

class Ingredient(IngredientBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)

# Планы питания
class MealPlanBase(BaseModel):
    recipe_id: int
    date: date
    meal_type: str  # breakfast, lunch, dinner, snack
    servings: int = 1

class MealPlanCreate(MealPlanBase):
    pass

class MealPlan(MealPlanBase):
    id: int
    user_id: int
    created_at: datetime
    recipe: Recipe
    
    model_config = ConfigDict(from_attributes=True)

# Список покупок
class ShoppingListItem(BaseModel):
    ingredient_name: str
    category: str
    total_quantity: float
    unit: str

class ShoppingListResponse(BaseModel):
    items_by_category: dict[str, List[ShoppingListItem]]
    total_items: int

# Авторизация
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None