README for Product Recommendation System with FastAPI
Overview
This project is a FastAPI backend for an e-commerce product recommendation system.
It provides RESTful API endpoints to manage products, users, purchases, and product recommendations.
The backend uses SQLAlchemy with SQLite for data storage and supports basic personalized recommendations based on user purchase history.

Features
CRUD operations for products and users

Purchase recording for users buying products

Recommendations ranked by what users with overlapping purchases bought (simple collaborative filtering)

Data validation and serialization with Pydantic models

Automatic interactive API documentation using Swagger UI (FastAPI built-in)

Project Structure
models.py: SQLAlchemy models defining Products, Users, and Purchases tables with relationships

app.py: FastAPI app defining API routes and database connection setup

sample.db: SQLite database file created at runtime

Installation
Clone the repository or copy files.

Set up a Python virtual environment and activate it:

bash
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate # Linux/macOS
Install dependencies:

bash
pip install -r requirements.txt
Run the FastAPI server:

bash
uvicorn app:app --reload
Usage
API Endpoints Examples
Create Product
POST /products/
Body:

json
{
  "name": "Conditioner",
  "description": "Sebamed conditioner",
  "price": 500,
  "in_stock": true
}
List Products
GET /products/

Create User
POST /users/
Body:

json
{
  "name": "John Doe",
  "email": "john@example.com"
}
Record Purchase
POST /purchases/
Body:

json
{
  "user_id": 1,
  "product_id": 2
}
Get Recommendations
GET /recommendations/{user_id}
Returns in-stock products the user hasn't bought, best match first. Unknown users get a 404.

Recommendation Logic
1. Find similar users: anyone who bought at least one product this user bought.
2. Rank the products this user hasn't bought by how many similar users bought them.
3. Break ties by how many users bought the product overall, so a new user sees the most popular items.
4. Leave out products that are out of stock.

Tests
bash
pytest

Next Steps & Improvements
Weight similar users by how much their purchases overlap, or add content-based filtering

Add user authentication and authorization

Implement product categories, ratings, and reviews

Add cart and order management

Integrate payment gateways such as PayPal

Use production-grade database like PostgreSQL

Add pagination, filtering, and sorting to API endpoints

Add a CI/CD pipeline

Containerize using Docker and deploy to cloud platforms

Notes
After any model changes, delete sample.db to recreate tables

Interactive API docs available at http://127.0.0.1:8000/docs

This project is a solid foundation to build a scalable, personalized e-commerce backend using FastAPI.
