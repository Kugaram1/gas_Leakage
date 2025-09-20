from pymongo import MongoClient

uri = "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(uri)

db = client["myDatabase"]
collection = db["myCollection"]

collection.insert_one({"name": "Test", "role": "Student"})

for doc in collection.find():
    print(doc)
