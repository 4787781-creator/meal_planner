from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Text, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

# Таблица для связи многие-ко-многим рецептов и ингредиентов
recipe_ingredient = Table(
    'recipe_ingredient',
    Base.metadata,
    Column('recipe_id', Integer, ForeignKey('recipes.id'), primary_key=True),
    Column('ingredient_id', Integer, ForeignKey('ingredients.id'), primary_key=True),
    Column('quantity', Float, nullable=False),
    Column('unit', String(20), nullable=False),  # г, мл, шт, ч.л., ст.л.
)

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    recipes = relationship("Recipe", back_populates="user")
    meal_plans = relationship("MealPlan", back_populates="user")

class Recipe(Base):
    __tablename__ = "recipes"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    instructions = Column(Text, nullable=False)
    prep_time = Column(Integer, nullable=True)  # в минутах
    cook_time = Column(Integer, nullable=True)  # в минутах
    servings = Column(Integer, default=1)
    
    # КБЖУ (можно рассчитывать автоматически из ингредиентов)
    calories = Column(Float, default=0)  # ккал
    protein = Column(Float, default=0)   # г
    fat = Column(Float, default=0)       # г
    carbs = Column(Float, default=0)     # г
    
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    user = relationship("User", back_populates="recipes")
    ingredients = relationship("Ingredient", secondary=recipe_ingredient, back_populates="recipes")
    meal_plans = relationship("MealPlan", back_populates="recipe")

class Ingredient(Base):
    __tablename__ = "ingredients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    category = Column(String(50), nullable=False)  # овощи, фрукты, мясо, молочка и т.д.
    
    # Нутриенты на 100г
    calories_per_100g = Column(Float, default=0)  # ккал/100г
    protein_per_100g = Column(Float, default=0)   # г/100г
    fat_per_100g = Column(Float, default=0)       # г/100г
    carbs_per_100g = Column(Float, default=0)     # г/100г
    
    # Стандартная единица измерения
    default_unit = Column(String(20), default="г")
    
    recipes = relationship("Recipe", secondary=recipe_ingredient, back_populates="ingredients")

class MealPlan(Base):
    __tablename__ = "meal_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    recipe_id = Column(Integer, ForeignKey("recipes.id"))
    date = Column(Date, nullable=False, index=True)
    meal_type = Column(String(20), nullable=False)  # breakfast, lunch, dinner, snack
    servings = Column(Integer, default=1)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    user = relationship("User", back_populates="meal_plans")
    recipe = relationship("Recipe", back_populates="meal_plans")