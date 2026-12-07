import psycopg2
import os

from dotenv import load_dotenv

load_dotenv()


def get_db_connection():

    connection = psycopg2.connect(
        os.getenv("DATABASE_URL")
    )

    return connection


if __name__ == "__main__":

    connection = None

    try:

        connection = get_db_connection()

        print("Neon PostgreSQL Connected Successfully!")

        cursor = connection.cursor()

        cursor.execute("SELECT current_database()")

        result = cursor.fetchone()

        print("Connected Database:", result[0])

        cursor.close()

        connection.close()

        print("Connection Closed Successfully!")

    except Exception as error:

        print("Neon Connection Failed:", error)

    finally:

        if connection is not None and not connection.closed:
            connection.close()
            

# import mysql.connector
# import os

# from dotenv import load_dotenv

# load_dotenv()


# def get_db_connection():

#     connection = mysql.connector.connect(

#         host=os.getenv("DB_HOST"),
#         user=os.getenv("DB_USER"),
#         password=os.getenv("DB_PASSWORD"),
#         database=os.getenv("DB_NAME"),
#         port=int(os.getenv("DB_PORT"))

#     )

#     return connection


# if __name__ == "__main__":

#     try:

#         connection = get_db_connection()

#         if connection.is_connected():

#             print("MySQL Connected Successfully!")

#             cursor = connection.cursor()

#             cursor.execute("SELECT DATABASE()")

#             result = cursor.fetchone()

#             print("Connected Database:", result[0])

#             cursor.close()

#             connection.close()

#             print("Connection Closed Successfully!")

#     except mysql.connector.Error as error:

#         print("MySQL Connection Failed:", error)