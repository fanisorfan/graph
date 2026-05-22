import csv
import time
from neo4j import GraphDatabase

def main():
    uri = "bolt://localhost:7687"
    username = "neo4j"
    password = "password"
    
    print("Connecting to Neo4j database...")
    driver = None
    retries = 5
    for i in range(retries):
        try:
            driver = GraphDatabase.driver(uri, auth=(username, password))
            driver.verify_connectivity()
            print("Connected successfully to Neo4j!")
            break
        except Exception as e:
            print(f"Connection attempt {i+1}/{retries} failed: {e}")
            if i < retries - 1:
                print("Waiting 3 seconds before retrying...")
                time.sleep(3)
            else:
                print("Could not connect to Neo4j. Please make sure the service is running.")
                return

    try:
        # Step 1: Clear existing database content
        print("\nClearing existing database content...")
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared.")

        # Step 2: Import data from CSVs
        print("\nImporting nodes and relationships from CSV files...")

        # 2a. Import People
        people = []
        with open('people.csv', mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                p_id = int(row['id'])
                name = row['name']
                age = int(row['age']) if row['age'] else None
                city = row['city']
                gender = row.get('gender') if row.get('gender') else None
                people.append({"id": p_id, "name": name, "age": age, "city": city, "gender": gender})
        
        with driver.session() as session:
            session.run(
                """
                UNWIND $people AS p
                CREATE (person:Person {
                    id: p.id,
                    name: p.name,
                    age: p.age,
                    city: p.city,
                    gender: p.gender
                })
                """,
                people=people
            )
            print(f"Imported {len(people)} Person nodes.")

        # 2b. Import Hobbies
        hobbies = []
        with open('hobbies.csv', mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                h_id = int(row['hobby_id'])
                name = row['name']
                hobbies.append({"id": h_id, "name": name})

        with driver.session() as session:
            session.run(
                """
                UNWIND $hobbies AS h
                CREATE (hobby:Hobby {
                    id: h.id,
                    name: h.name
                })
                """,
                hobbies=hobbies
            )
            print(f"Imported {len(hobbies)} Hobby nodes.")

        # 2c. Import Friendships
        friendships = []
        with open('friendships.csv', mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                p1_id = int(row['person1_id'])
                p2_id = int(row['person2_id'])
                since = int(row['since'])
                friendships.append({"p1_id": p1_id, "p2_id": p2_id, "since": since})

        with driver.session() as session:
            session.run(
                """
                UNWIND $friendships AS f
                MATCH (p1:Person {id: f.p1_id})
                MATCH (p2:Person {id: f.p2_id})
                CREATE (p1)-[:FRIEND {since: f.since}]->(p2)
                """,
                friendships=friendships
            )
            print(f"Imported {len(friendships)} FRIEND relationships.")

        # 2d. Import Likes
        likes = []
        with open('likes.csv', mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                person_id = int(row['person_id'])
                hobby_id = int(row['hobby_id'])
                likes.append({"person_id": person_id, "hobby_id": hobby_id})

        with driver.session() as session:
            session.run(
                """
                UNWIND $likes AS l
                MATCH (p:Person {id: l.person_id})
                MATCH (h:Hobby {id: l.hobby_id})
                CREATE (p)-[:LIKES]->(h)
                """,
                likes=likes
            )
            print(f"Imported {len(likes)} LIKES relationships.")

        print("\nDatabase initialization complete! Running queries...")

        # Helper function to print results in markdown format
        def run_and_print_query(title, cypher_query, keys):
            print(f"\n### {title}")
            print(f"**Cypher Query:**\n```cypher\n{cypher_query.strip()}\n```\n")
            with driver.session() as session:
                result = session.run(cypher_query)
                records = list(result)
                if not records:
                    print("No results found.\n")
                    return
                
                # Format headers
                headers = " | ".join(keys)
                separator = " | ".join(["---"] * len(keys))
                print(f"| {headers} |")
                print(f"| {separator} |")
                
                for record in records:
                    row_vals = []
                    for key in keys:
                        val = record.get(key)
                        if val is None:
                            row_vals.append("")
                        elif isinstance(val, list):
                            row_vals.append(", ".join(map(str, val)))
                        else:
                            row_vals.append(str(val))
                    print(f"| {' | '.join(row_vals)} |")
                print()

        # Run the 9 queries
        
        # a. List all people
        run_and_print_query(
            "a. List all people",
            """
            MATCH (p:Person)
            RETURN p.id AS id, p.name AS name, p.age AS age, p.city AS city, p.gender AS gender
            ORDER BY id
            """,
            ["id", "name", "age", "city", "gender"]
        )

        # b. Find all friends of Alice
        run_and_print_query(
            "b. Find all friends of Alice",
            """
            MATCH (p:Person {name: 'Alice'})-[:FRIEND]-(f:Person)
            RETURN f.name AS friend_name
            ORDER BY friend_name
            """,
            ["friend_name"]
        )

        # c. Find all people living in Paris
        run_and_print_query(
            "c. Find all people living in Paris",
            """
            MATCH (p:Person {city: 'Paris'})
            RETURN p.name AS name, p.age AS age, p.gender AS gender
            ORDER BY name
            """,
            ["name", "age", "gender"]
        )

        # d. Find all friendship pairs (name1, name2) with the year they became friends
        run_and_print_query(
            "d. Find all friendship pairs (name1, name2) with the year they became friends",
            """
            MATCH (p1:Person)-[r:FRIEND]-(p2:Person)
            WHERE p1.id < p2.id
            RETURN p1.name AS name1, p2.name AS name2, r.since AS since
            ORDER BY since, name1
            """,
            ["name1", "name2", "since"]
        )

        # e. Count number of friends each person has
        run_and_print_query(
            "e. Count number of friends each person has",
            """
            MATCH (p:Person)
            OPTIONAL MATCH (p)-[:FRIEND]-(f:Person)
            RETURN p.name AS name, count(f) AS friend_count
            ORDER BY friend_count DESC, name
            """,
            ["name", "friend_count"]
        )

        # f. Find all people who like Cooking
        run_and_print_query(
            "f. Find all people who like Cooking",
            """
            MATCH (p:Person)-[:LIKES]->(h:Hobby {name: 'Cooking'})
            RETURN p.name AS name
            ORDER BY name
            """,
            ["name"]
        )

        # g. Find friends who share at least one hobby
        run_and_print_query(
            "g. Find friends who share at least one hobby",
            """
            MATCH (p1:Person)-[:FRIEND]-(p2:Person)
            WHERE p1.id < p2.id
            MATCH (p1)-[:LIKES]->(h:Hobby)<-[:LIKES]-(p2)
            RETURN p1.name AS name1, p2.name AS name2, collect(h.name) AS shared_hobbies
            ORDER BY name1, name2
            """,
            ["name1", "name2", "shared_hobbies"]
        )

        # h. Count hobbies by city
        run_and_print_query(
            "h. Count hobbies by city",
            """
            MATCH (p:Person)-[:LIKES]->(h:Hobby)
            RETURN p.city AS city, h.name AS hobby, count(p) AS count
            ORDER BY city, count DESC, hobby
            """,
            ["city", "hobby", "count"]
        )

        # i. Most popular hobby
        # This handles ties by returning all hobbies with the maximum count
        run_and_print_query(
            "i. Most popular hobby",
            """
            MATCH (p:Person)-[:LIKES]->(h:Hobby)
            WITH h.name AS hobby, count(p) AS count
            WITH collect({hobby: hobby, count: count}) AS list, max(count) AS maxCount
            UNWIND list AS item
            WITH item, maxCount
            WHERE item.count = maxCount
            RETURN item.hobby AS hobby, item.count AS count
            ORDER BY hobby
            """,
            ["hobby", "count"]
        )

    finally:
        if driver:
            driver.close()
            print("Neo4j driver connection closed.")

if __name__ == "__main__":
    main()
