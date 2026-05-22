# Neo4j Graph Database Project

This project demonstrates how to set up a local Neo4j graph database, import relational data from CSV files using a Python script, and execute a suite of Cypher queries to answer specific questions about the data.

---

## Dataset Description

The project utilizes 4 CSV files representing a social network with user profiles, friendships, hobbies, and hobby preferences:

1. **`people.csv`**: Contains profile information about individuals.
   * Attributes: `id`, `name`, `age`, `city`, `gender`
2. **`friendships.csv`**: Describes relationships between people.
   * Attributes: `person1_id`, `person2_id`, `since` (year of friendship)
3. **`hobbies.csv`**: Lists available hobbies.
   * Attributes: `hobby_id`, `name`
4. **`likes.csv`**: Maps people to their liked hobbies.
   * Attributes: `person_id`, `hobby_id`

---

## File Structure

* `people.csv`, `friendships.csv`, `hobbies.csv`, `likes.csv` — Raw dataset files.
* `import_and_query.py` — Main Python script to clear database, import the CSV records as graph nodes/edges, and run Cypher queries.
* `README.md` — Project documentation and setup guide.

---

## Prerequisites

Before running the import script, make sure you have the following installed:

1. **Neo4j** (Community Edition, Desktop, or running via Docker)
2. **Python 3.x**
3. **Neo4j Python Driver**:
   ```bash
   pip install neo4j
   ```

---

## Installation & Setup

### 1. Start Neo4j
If Neo4j is installed via **Homebrew** (macOS):
* **Set initial password** (do this before starting the service for the first time):
  ```bash
  neo4j-admin dbms set-initial-password password
  ```
* **Start service**:
  ```bash
  neo4j start
  ```
* **Verify status**:
  ```bash
  neo4j status
  ```
The database will be active at `bolt://localhost:7687` and the browser console will be accessible at `http://localhost:7474`.

### 2. Populate and Query the Graph
Run the Python script in the repository directory to clean the database, import all tables, and display query results:
```bash
python3 import_and_query.py
```

---

## Cypher Queries Supported

The script automatically executes and prints the results for the following 9 queries:

### a. List all people
Lists every person with their profile attributes.
```cypher
MATCH (p:Person)
RETURN p.id AS id, p.name AS name, p.age AS age, p.city AS city, p.gender AS gender
ORDER BY id
```

### b. Find all friends of Alice
Lists the names of all direct friends of Alice.
```cypher
MATCH (p:Person {name: 'Alice'})-[:FRIEND]-(f:Person)
RETURN f.name AS friend_name
ORDER BY friend_name
```

### c. Find all people living in Paris
Lists everyone residing in Paris.
```cypher
MATCH (p:Person {city: 'Paris'})
RETURN p.name AS name, p.age AS age, p.gender AS gender
ORDER BY name
```

### d. Find all friendship pairs with the year they became friends
Finds unique friendship pairs and the year they started.
```cypher
MATCH (p1:Person)-[r:FRIEND]-(p2:Person)
WHERE p1.id < p2.id
RETURN p1.name AS name1, p2.name AS name2, r.since AS since
ORDER BY since, name1
```

### e. Count number of friends each person has
Calculates the count of friends for each individual.
```cypher
MATCH (p:Person)
OPTIONAL MATCH (p)-[:FRIEND]-(f:Person)
RETURN p.name AS name, count(f) AS friend_count
ORDER BY friend_count DESC, name
```

### f. Find all people who like Cooking
Retrieves names of individuals who like the hobby 'Cooking'.
```cypher
MATCH (p:Person)-[:LIKES]->(h:Hobby {name: 'Cooking'})
RETURN p.name AS name
ORDER BY name
```

### g. Find friends who share at least one hobby
Identifies direct friendship pairs who also share at least one common hobby preference.
```cypher
MATCH (p1:Person)-[:FRIEND]-(p2:Person)
WHERE p1.id < p2.id
MATCH (p1)-[:LIKES]->(h:Hobby)<-[:LIKES]-(p2)
RETURN p1.name AS name1, p2.name AS name2, collect(h.name) AS shared_hobbies
ORDER BY name1, name2
```

### h. Count hobbies by city
Counts the count of occurrences of each hobby preference grouped by city.
```cypher
MATCH (p:Person)-[:LIKES]->(h:Hobby)
RETURN p.city AS city, h.name AS hobby, count(p) AS count
ORDER BY city, count DESC, hobby
```

### i. Most popular hobby
Identifies the hobby (or hobbies, in case of a tie) with the highest number of likes.
```cypher
MATCH (p:Person)-[:LIKES]->(h:Hobby)
WITH h.name AS hobby, count(p) AS count
WITH collect({hobby: hobby, count: count}) AS list, max(count) AS maxCount
UNWIND list AS item
WITH item, maxCount
WHERE item.count = maxCount
RETURN item.hobby AS hobby, item.count AS count
ORDER BY hobby
```
