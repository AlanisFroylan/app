import os

user = os.getenv('MYSQL_USER')
password = os.getenv('MYSQL_PASSWORD')
host = os.getenv('MYSQL_HOST')
database = os.getenv('MYSQL_DATABASE')

class Config:
    DEBUG = False
    TESTING = False
    SECRET_KEY = "HG00NCJVdYQNJQVYMWyh"
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{user}:{password}@{host}:3306/{database}?charset=utf8" 
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = "EuqnHhoqugwsbd9WnURaxU72PzMjdckQoaKwugAA"
    JWT_ACCESS_TOKEN_EXPIRES = 600
