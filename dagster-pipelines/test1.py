from pyspark.sql import SparkSession

# 1. Connect to Spark Connect
spark = SparkSession.builder.remote("sc://0.tcp.in.ngrok.io:15572").getOrCreate()

# --- SCHEMA MANAGEMENT ---
target_schema = "test1"

# print("Currently existing schemas in the metastore:")
# spark.sql("SHOW DATABASES").show()

print(f"Creating schema '{target_schema}' if it doesn't exist...")
# This registers the logical database in Postgres!
spark.sql(f"CREATE DATABASE IF NOT EXISTS {target_schema}")

# Tell Spark to use this schema for the rest of the session
spark.sql(f"USE {target_schema}")
# -------------------------

print("\nCreating test data...")
data = [("Laptop", 1200), ("Monitor", 300), ("Desk", 450)]
df = spark.createDataFrame(data, ["Product", "Price"])

# Notice we can explicitly prefix the table name with the schema name
table_name = f"{target_schema}.hf_catalog_test"

print(f"Saving managed table '{table_name}'...")
try:
    df.coalesce(1).write.format("delta").mode("overwrite").saveAsTable(table_name)
    print("✅ Successfully wrote table!")
    
    print("\nReading table back from the specific schema:")
    spark.table(table_name).show()
    
    # Show tables specifically inside your new schema
    print(f"\nListing all tables in the '{target_schema}' schema:")
    spark.sql(f"SHOW TABLES IN {target_schema}").show()

except Exception as e:
    print("❌ Failed to interact with the Catalog.")
    print(e)
finally:
    spark.stop()