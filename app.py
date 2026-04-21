from flask import Flask, request, jsonify
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
import redis
import json  

app = Flask(__name__)

# Configuración MongoDB
app.config["MONGO_URI"] = "mongodb://localhost:27017/vehiculos"
mongo = PyMongo(app)

cache = redis.Redis(host='localhost', port=6379, db=2)


# Create
@app.route('/vehiculos', methods=['POST'])
def crear_vehiculo():
    datos = request.get_json(silent=True)
    if not datos:
        return jsonify({"error": "No hay datos"}), 400
    nuevo_id = mongo.db.vehiculo.insert_one({
        'vehiculo': datos.get('vehiculo'),
        'categoria': datos.get('categoria'),
        'peso': datos.get('peso'),
        'descripcion': datos.get('descripcion')
    }).inserted_id
    return jsonify({"mensaje": "Vehículo creado", "id": str(nuevo_id)}), 201

# Read
@app.route('/vehiculos', methods=['GET'])
def obtener_vehiculos():
    vehiculos = list(mongo.db.vehiculo.find())
    for v in vehiculos:
        v['_id'] = str(v['_id']) 
    return jsonify(vehiculos), 200

# Read por nombre con caché
@app.route('/vehiculos/<nombre>', methods=['GET'])
def obtener_un_vehiculo(nombre):
    busqueda_cache = cache.get(nombre)
    if busqueda_cache:
        return jsonify({
            "origen": "Caché (Redis)",
            "datos": json.loads(busqueda_cache)
        }), 200

    vehiculo_doc = mongo.db.vehiculo.find_one({'vehiculo': nombre})
    
    if vehiculo_doc:
        vehiculo_doc['_id'] = str(vehiculo_doc['_id'])
        nombre_v = vehiculo_doc.get('vehiculo', '')
        descripcion_v = vehiculo_doc.get('descripcion', '')
        
        if len(descripcion_v) <= 20:
            largo_nombre = len(nombre_v)
            
            if largo_nombre <= 5:
                tiempo = 15
            elif 5 < largo_nombre <= 10:
                tiempo = 20
            else:
                tiempo = 40
            
            # Guardar en Redis
            cache.set(nombre, json.dumps(vehiculo_doc), ex=tiempo)
            print(f"DEBUG: '{nombre_v}' guardado por {tiempo}s")
        else:
            print(f"DEBUG: '{nombre_v}' no se cachea (Descripción > 20)")

        return jsonify({
            "origen": "Base de Datos (MongoDB)",
            "datos": vehiculo_doc
        }), 200

    return jsonify({"error": "No encontrado"}), 404

# Update
@app.route('/vehiculos/<nombre>', methods=['PUT'])
def actualizar_vehiculo(nombre):
    datos = request.json
    resultado = mongo.db.vehiculo.update_one({'vehiculo': nombre}, {'$set': datos})
    if resultado.modified_count > 0:
        cache.delete(nombre)
        return jsonify({"mensaje": "Actualizado"}), 200
    return jsonify({"error": "No encontrado"}), 404

# Delete
@app.route('/vehiculos/<nombre>', methods=['DELETE'])
def eliminar_vehiculo(nombre):
    resultado = mongo.db.vehiculo.delete_one({'vehiculo': nombre})
    if resultado.deleted_count > 0:
        cache.delete(nombre)
        return jsonify({"mensaje": "Eliminado"}), 200
    return jsonify({"error": "No encontrado"}), 404

if __name__ == '__main__':
    app.run(debug=True)