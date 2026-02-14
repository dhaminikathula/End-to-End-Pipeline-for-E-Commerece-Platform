# End-to-End Data Engineering Pipeline for E-Commerce Platform

**Student Name:** Dhamini Sri Raja Jahnavi Kathula
**Roll Number:** 23P31A4477

## Project Overview
A production-ready, Dockerized end-to-end data engineering pipeline that simulates an e-commerce analytics system using PostgreSQL and Python.
This project demonstrates real-world data engineering concepts including data generation, ingestion, validation, transformation, dimensional modeling, and analytics.
This pipeline simulates how an e-commerce company processes transactional data into a structured data warehouse for analytics and reporting.

The pipeline includes:
   1. Synthetic Data Generation
   2. Staging Layer (Raw Data)
   3. Production Layer (Normalized 3NF)
   4. Data Quality Validation
   5. ETL Transformations
   6. Star Schema Data Warehouse
   7. Fact & Dimension Modeling (SCD Type 2)
   8. Aggregated Analytics Tables
   9. Dockerized Deployment
🏗 Architecture :-

Data Generation
        ↓
Staging Schema (Raw Layer)
        ↓
Production Schema (3NF Normalized)
        ↓
Data Warehouse (Star Schema)
        ↓
Analytics & Aggregations

Schema Layers:-
 
 | Layer          | Purpose                                     |
| -------------- | ------------------------------------------- |
| **Staging**    | Raw, unvalidated data                       |
| **Production** | Clean, normalized (3NF) transactional model |
| **Warehouse**  | Dimensional model (Star Schema)             |

🗄 Database Design :-
🔹 Production Schema (3NF)
   -- customers
   
   -- products

   -- transactions

   -- transaction_items

 Includes:
   -- Primary Keys

   -- Foreign Keys

   -- Constraints

   -- Indexes for performance

🔹 Data Warehouse (Star Schema)
   Dimensions:
      -- dim_customers (SCD Type 2)
      -- dim_products (SCD Type 2)
      -- dim_date
      -- dim_payment_method

   Fact Table:
      -- fact_sales

   Aggregation Tables:
      -- agg_daily_sales
      -- agg_product_performance

📊 Dimensional Modeling Strategy:-
   SCD Type 2 Implementation

   Both:
      -- dim_customers
      -- dim_products
   Track:
      -- effective_date
      -- end_date
      -- is_current
This allows historical tracking of attribute changes.

Date Dimension :-
   Pre-populated using generate_series for:
      -- Year
      -- Quarter
      -- Month
      -- Week
      -- Weekend flag
Ensures referential integrity with fact table.

🔁 Pipeline Steps :-
   1. Data Generation
      -- Creates synthetic customers, products, transactions

   2. Data Ingestion
      -- Loads into staging schema

   3. Data Quality Checks
      -- Validates nulls, constraints, consistency

   4. Transformation (ETL)
      -- Cleans and loads into production schema

   5. Warehouse Load
      -- Loads dimensions
      -- Loads fact table
      -- Applies SCD logic

   6. Analytics Generation
      -- Builds aggregate summary tables

🐳 Dockerized Deployment :- 

   The entire pipeline runs using Docker.

Services:
   -- PostgreSQL 14
   -- Python Pipeline Service

Run the Project :-

   docker compose up --build

The pipeline executes automatically. 

📁 Project Structure :-

├── config/
│   └── config.yaml
├── docker/
│   ├── docker-compose.yml
│   └── Dockerfile
├── sql/
│   └── ddl/
├── data/
├── logs/
├── src/
│   ├── data_generation/
│   ├── ingestion/
│   ├── transformations/
│   ├── warehouse/
│   └── analytics/
└── README.md

🛠 Technologies Used :- 
   -- Python 3.9
   -- PostgreSQL 14
   -- Docker & Docker Compose
   -- SQL (Advanced DDL & DML)
   -- Star Schema Modeling
   -- Slowly Changing Dimensions (SCD Type 2)

🔍 Example Analytical Queries :-

   Daily Revenue :
      SELECT full_date, total_revenue
      FROM warehouse.agg_daily_sales ads
      JOIN warehouse.dim_date dd
      ON ads.date_key = dd.date_key;
   
   Top Performing Products :
      SELECT dp.product_name, app.total_revenue
      FROM warehouse.agg_product_performance app
      JOIN warehouse.dim_products dp
      ON app.product_key = dp.product_key
      ORDER BY total_revenue DESC;

🎯 Learning Outcomes :

   This project demonstrates:
      -- End-to-end data pipeline design.
      -- Real-world warehouse modeling.
      -- ETL orchestration.
      -- Production-grade database design.
      -- Error debugging & schema management.