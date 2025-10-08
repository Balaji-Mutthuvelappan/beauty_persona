import os
import sys

# Save the original working directory
#original_directory = os.getcwd()

#os.chdir(r'X:\Prestige\Beauty\Data\001_DataProductDevelopment\Toolbox') #commented for testing phase #S:\Beauty_Data\Virtual_Environments\ToolBox
#os.chdir(r'S:\Beauty_Data\Virtual_Environments\ToolBox') #added during testing phase
#SCRIPTPATH = r'X:\Prestige\Beauty\Data\001_DataProductDevelopment\Toolbox\sql.py'
#sys.path.append(r'X:\Prestige\Beauty\Data\001_DataProductDevelopment\Toolbox')#commented for testing phase
#sys.path.append(r'X:\Prestige\Beauty\Data\001_DataProductDevelopment\Toolbox')#added during testing phase
#from sql import MSSQLClient
from bigquery_ops import BigQueryLoader
from google.oauth2 import service_account
import numpy as np
import pandas as pd
from datetime import datetime, date

key_path = r'key.json'#commented during testing phase ## Access BigQuery workspace through our credentialskey_path = 'S:\Beauty_Data\Virtual_Environments\ToolBox\key.json'credentials = service_account.Credentials.from_service_account_file(key_path)
#key_path = "C:\\Users\\Balaji.Muthuvelapp77\\OneDrive - THG\\DESKTOP\\Adhoc Task\\Propensity Model\\Toolbox\\agile-bonbon-662-53c306e3dce7.json"
#added during testing phase

credentials = service_account.Credentials.from_service_account_file(key_path)
PROJECT = 'thg-beauty'
bq_loader = BigQueryLoader(PROJECT, credentials)
#user_level_data_dataset = bq_loader.exec_bq_query(user_level_data)



def pull_customer_persona_data():
   #Dates can be customized we can change it in the future
    query = f"""
-- Demographic to be added
WITH Base_Data AS (
    SELECT
        T.Business_Unit,
        T.Site,
        T.Site_Key,
        T.Country_Group,
        --T.Prestige_Region,--Newly added
        --region logic for NPD,
        CASE  
        WHEN T.Country_Group IN ('UK','Europe') AND T.Prestige_Region !='Store' THEN T.Country_Group
        WHEN T.Country_Group = '' THEN T.Prestige_Region
        WHEN T.Prestige_Region ='Store' THEN T.Prestige_Region
        ELSE 'ROW' END Region_for_npd,
        --T.Prestige_Region,
        T.Customer_Key,
        T.Order_Number,
        T.Product_Id,
        --T.Category,
         CASE 
            WHEN T.Site_Key IN (166,350) AND T.Country_Group = 'US' 
                THEN T.US_Category
            ELSE T.Category
        END AS Category,
        T.Brand_Name,
        T.Order_Date,
        SUM(T.Total_Revenue) AS Total_Revenue,
        SUM(T.Product_Revenue) AS Product_Revenue,
        COALESCE(SUM(T.List_Price),0) list_revenue, -- newly added
        SUM(CASE WHEN T.RRP_To_List_Price_Markdown = 0 THEN T.Units ELSE 0 END) AS FullPrice_Units,
        SUM(T.RRP) AS RRP,
        SUM(T.Units) AS Units,
        SUM(T.Refunded_Units) AS Refunded_Units,
        SUM(T.Total_Net_Revenue) as Total_Net_Revenue,
        sum(t.GP) as GP
        --COUNT(DISTINCT T.Product_Key ) as no_of_products -- newly added
    FROM `thg-beauty.Beauty_Data.Customer_Product` T
    --LEFT JOIN (
    --    SELECT customer_key 
    --   FROM thg-beauty.Customer_Segmentations.Bulk_Buyer_class 
    --    WHERE bb_flag = 1
    --) bb ON T.Customer_Key = bb.customer_key
    WHERE 
        T.Order_Date >= DATE_SUB(CURRENT_DATE(), INTERVAL 365 DAY) --Regular code
       -- T.Order_Date BETWEEN '2023-09-03' AND '2024-09-02' --PRE
       --T.Order_Date BETWEEN '2024-09-03' AND '2025-09-02' -- POST
        --AND T.Order_Sequence_No > 1
        --AND T.Site_Key = 37
        AND T.Units > 0
        AND T.Is_GWP = 0
        --AND bb.customer_key IS NULL
    GROUP BY
        T.Business_Unit,
        T.Site,
        T.Site_Key,
        T.Country_Group,
        --T.Prestige_Region,
        T.Customer_Key,
        T.Order_Number,
        T.Product_Id,
        --T.Category,
        Category,
        T.Brand_Name,
        T.Order_Date,
        Region_for_npd
),

Lifetime AS (
    SELECT
        Customer_Key,
        MIN(Order_Date) AS First_Order_Date,
        MAX(Order_Date) AS Last_Order_Date_All,
        COUNT(DISTINCT Order_Number) AS Lifetime_Orders,
        SUM(Total_Revenue) AS Lifetime_Revenue,
        SUM(Units) AS Lifetime_Units
    FROM `thg-beauty.Beauty_Data.Customer_Product`
    WHERE 
    --Site_Key = 37
       Units > 0
      AND Is_GWP = 0
    GROUP BY Customer_Key),

NPD_Flag AS (
    SELECT DISTINCT Product_Id, Site_Name, First_Order, NPD_End,Region
    FROM `thg-beauty.NPD_new_product.products_fod`
),

Subscription_Flag AS (
    SELECT DISTINCT Order_Number
    FROM `thg-beauty.SUBS.Subs_Daily_Sales_F`
    WHERE Child_State = 'Active'
      AND Child_Date >= DATE_SUB(CURRENT_DATE(), INTERVAL 365 DAY) 
      AND LOWER(Product_Title) NOT LIKE '%delivery'
),

Advent_Flag AS (
    SELECT DISTINCT Product_Id, Product_Site_Key
    FROM `thg-beauty.SUBS.Advent_Calendar_SKU`
)

SELECT 
    B.Business_Unit,
    B.Site,
    B.Country_Group,
    --B.Prestige_Region,
    B.Customer_Key,

    -- Purchase behavior
    SUM(B.Total_Revenue) AS Revenue,
    SUM(Total_Net_Revenue) As net_revenue,
    sum(list_revenue) as list_revenue,-- newly added
    SUM(Product_Revenue) AS Product_Revenue,
    SUM(B.FullPrice_Units) / SUM(B.Units) AS Pct_Products_FullPrice,--newly added.
    CASE WHEN SUM(B.FullPrice_Units) = SUM(B.Units) THEN 'Yes' ELSE 'No' END AS Bought_All_FullPrice,--newly added
    SUM(GP) as GP,
    SUM(RRP) as RRP,
    SUM(B.Total_Revenue) / COUNT(DISTINCT B.Order_Number) AS AOV,
    SUM(B.Total_Revenue) / SUM(B.Units) AS AIV,
    ((SUM(B.RRP) - SUM(B.Product_Revenue)) / SUM(B.RRP))*100 AS Discount_Percentage,
    SUM(B.Refunded_Units) / SUM(B.Units) AS Return_Rate,
    DATE_DIFF(CURRENT_DATE(), MAX(B.Order_Date), DAY) AS Recency_Days,
    SUM(B.Units) / COUNT(DISTINCT B.Order_Number) AS Basket_Size,
    COUNT(DISTINCT B.Order_Number) as no_of_orders,
    COUNT(DISTINCT B.Product_Id ) as no_of_products, --newly added
    SAFE_DIVIDE(SUM(B.GP), SUM(B.Total_Net_Revenue)) * 100 AS gp_rate,
    MAX(Order_Date) as last_Order_Date, -- for new_customers

    --(SUM(B.Product_Revenue) / SUM(B.Total_Net_Revenue)) * 100 AS gp_rate,--newly added


    -- Category and Brand Affiliates
    COUNT(DISTINCT B.Category) AS Categories_Purchased,

    -- % by Orders (Order Share)
    --COUNT(DISTINCT CASE WHEN B.Category = 'Body' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Body_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Skin' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Skin_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Cosmetics' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Cosmetics_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Hair' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS HairCare_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Fragrance' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Fragrance_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Beauty Box' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Beauty_Box_Purchase_Orders_Pct,
    --COUNT(DISTINCT CASE WHEN B.Category = 'Others' THEN B.Order_Number END) / COUNT(DISTINCT B.Order_Number) AS Others_Purchase_Orders_Pct,

    -- Brand and Category Loyalty 
    COUNT(DISTINCT B.Brand_Name) AS Brands_Purchased,
    CASE WHEN COUNT(DISTINCT B.Brand_Name) <= 2 THEN 'Yes' ELSE 'No' END AS Loyal_to_brand,
    CASE WHEN COUNT(DISTINCT B.Category) <= 2 THEN 'Yes' ELSE 'No' END AS Loyal_to_category,

    -- New Launch Adoption
    COUNT(DISTINCT CASE WHEN NPD.Product_Id IS NOT NULL THEN B.Product_Id END) AS New_Launch_Products_Purchased,

    -- Subscription Adoption
    CASE WHEN COUNT(DISTINCT Sub.Order_Number) > 0 THEN 'Yes' ELSE 'No' END AS Subscription_Customer,

    -- Advent Calendar Adoption Flag
    CASE WHEN COUNT(DISTINCT Advent.Product_Id) > 0 THEN 'Yes' ELSE 'No' END AS Advent_Customer,

    DATE_DIFF(CURRENT_DATE(), ANY_VALUE(L.First_Order_Date), DAY) AS Tenure_Days_from_first_order,
    ANY_VALUE(L.Lifetime_Orders) as Life_time_orders,

FROM Base_Data B

LEFT JOIN NPD_Flag NPD
    ON B.Product_Id = NPD.Product_Id 
    AND B.Site = NPD.Site_Name
    AND B.Order_Date BETWEEN NPD.First_Order AND NPD.NPD_End
    AND B.Region_for_npd = NPD.Region

LEFT JOIN Subscription_Flag Sub
    ON B.Order_Number = Sub.Order_Number

LEFT JOIN Advent_Flag Advent
    ON B.Product_Id = Advent.Product_Id AND B.Site_Key = Advent.Product_Site_Key

LEFT JOIN Lifetime L
        ON B.Customer_Key = L.Customer_Key

GROUP BY 
    B.Business_Unit,
    B.Site,
    B.Country_Group,
    --B.Prestige_Region,
    B.Customer_Key;


    """

    user_level_data_dataset = bq_loader.exec_bq_query(query)
    # user_level_data_dataset.to_csv('user_level_data_dataset.csv')
    return user_level_data_dataset

# os.chdir(original_directory)

#Old code changed on 07-04-2025 above code is the new one
# def pull_customer_category_data(start_date_train,end_date_train,site_key,country_name,prestige_region):
#     user_level_data =f"""
#    SELECT 
#     cp.Customer_Key,
#     -- Category No of times this category was bought-- 
#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN 1 ELSE 0 END) AS Beauty_Box,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN 1 ELSE 0 END) AS Skin,
#     SUM(CASE WHEN cp.Category = 'Body' THEN 1 ELSE 0 END) AS Body,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN 1 ELSE 0 END) AS Cosmetics,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN 1 ELSE 0 END) AS Hair,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN 1 ELSE 0 END) AS Fragrance,
#     SUM(CASE WHEN cp.Category = 'Others' THEN 1 ELSE 0 END) AS Others,
#     -- Units-- no of units was bought in the cateogry 
#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN cp.Units ELSE 0 END) AS Beauty_Box_Units,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN cp.Units ELSE 0 END) AS Skin_Units,
#     SUM(CASE WHEN cp.Category = 'Body' THEN cp.Units ELSE 0 END) AS Body_Units,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN cp.Units ELSE 0 END) AS Cosmetics_Units,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN cp.Units ELSE 0 END) AS Hair_Units,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN cp.Units ELSE 0 END) AS Fragrance_Units,
#     SUM(CASE WHEN cp.Category = 'Others' THEN cp.Units ELSE 0 END) AS Others_Units,
#     -- Distinct Order Numbers per Category
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Beauty Box' THEN cp.Order_Number END) AS Beauty_Box_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Skin' THEN cp.Order_Number END) AS Skin_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Body' THEN cp.Order_Number END) AS Body_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Cosmetics' THEN cp.Order_Number END) AS Cosmetics_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Hair' THEN cp.Order_Number END) AS Hair_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Fragrance' THEN cp.Order_Number END) AS Fragrance_Order_Count,
#     COUNT(DISTINCT CASE WHEN cp.Category = 'Others' THEN cp.Order_Number END) AS Others_Order_Count,
#     -- RRP
#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN cp.RRP ELSE 0 END) AS Beauty_Box_RRP,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN cp.RRP ELSE 0 END) AS Skin_RRP,
#     SUM(CASE WHEN cp.Category = 'Body' THEN cp.RRP ELSE 0 END) AS Body_RRP,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN cp.RRP ELSE 0 END) AS Cosmetics_RRP,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN cp.RRP ELSE 0 END) AS Hair_RRP,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN cp.RRP ELSE 0 END) AS Fragrance_RRP,
#     SUM(CASE WHEN cp.Category = 'Others' THEN cp.RRP ELSE 0 END) AS Others_RRP,
#     -- List Price
#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN cp.List_Price ELSE 0 END) AS Beauty_Box_List_Price,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN cp.List_Price ELSE 0 END) AS Skin_List_Price,
#     SUM(CASE WHEN cp.Category = 'Body' THEN cp.List_Price ELSE 0 END) AS Body_List_Price,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN cp.List_Price ELSE 0 END) AS Cosmetics_List_Price,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN cp.List_Price ELSE 0 END) AS Hair_List_Price,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN cp.List_Price ELSE 0 END) AS Fragrance_List_Price,
#     SUM(CASE WHEN cp.Category = 'Others' THEN cp.List_Price ELSE 0 END) AS Others_List_Price,
#     -- Total Revenue
#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN cp.Total_Revenue ELSE 0 END) AS Beauty_Box_Revenue,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN cp.Total_Revenue ELSE 0 END) AS Skin_Revenue,
#     SUM(CASE WHEN cp.Category = 'Body' THEN cp.Total_Revenue ELSE 0 END) AS Body_Revenue,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN cp.Total_Revenue ELSE 0 END) AS Cosmetics_Revenue,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN cp.Total_Revenue ELSE 0 END) AS Hair_Revenue,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN cp.Total_Revenue ELSE 0 END) AS Fragrance_Revenue,
#     SUM(CASE WHEN cp.Category = 'Others' THEN cp.Total_Revenue ELSE 0 END) AS Others_Revenue,

#     SUM(cp.Total_Revenue) AS total_revenue,
#     COUNT(DISTINCT cp.Order_Number) AS no_of_orders,
# #     -- Product Revenue - will be usefule for calculating total_discount

#     SUM(CASE WHEN cp.Category = 'Beauty Box' THEN cp.Product_Revenue ELSE 0 END) AS Beauty_Box_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Skin' THEN cp.Product_Revenue ELSE 0 END) AS Skin_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Body' THEN cp.Product_Revenue ELSE 0 END) AS Body_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Cosmetics' THEN cp.Product_Revenue ELSE 0 END) AS Cosmetics_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Hair' THEN cp.Product_Revenue ELSE 0 END) AS Hair_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Fragrance' THEN cp.Product_Revenue ELSE 0 END) AS Fragrance_product_Revenue,
#     SUM(CASE WHEN cp.Category = 'Others' THEN cp.Product_Revenue ELSE 0 END) AS Others_product_Revenue,


#     -- Recency
#     DATE_DIFF(CURRENT_DATE, MAX(CASE WHEN cp.Category = 'Beauty Box' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END), DAY) AS Beauty_Box_Recency_Days,
#     DATE_DIFF(CURRENT_DATE, MAX(CASE WHEN cp.Category = 'Skin' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END), DAY) AS Skin_Recency_Days,
#     DATE_DIFF(CURRENT_DATE, MAX(CASE WHEN cp.Category = 'Body' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END), DAY) AS Body_Recency_Days,
#     DATE_DIFF(
#       CURRENT_DATE, 
#       MAX(CASE WHEN cp.Category = 'Cosmetics' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END),
#       DAY
#     ) AS Cosmetics_Recency_Days,
#     DATE_DIFF(
#       CURRENT_DATE, 
#       MAX(CASE WHEN cp.Category = 'Hair' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END),
#       DAY
#     ) AS Hair_Recency_Days,
#     DATE_DIFF(
#       CURRENT_DATE, 
#       MAX(CASE WHEN cp.Category = 'Fragrance' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END),
#       DAY
#     ) AS Fragrance_Recency_Days,
#       DATE_DIFF(
#       CURRENT_DATE, 
#      MAX(CASE WHEN cp.Category = 'Others' AND cp.Units > 0 THEN cp.Order_Date ELSE NULL END),
#       DAY
#    ) AS Others_Recency_Days

# FROM thg-beauty.Beauty_Data.Customer_Product cp
# LEFT JOIN (select customer_key from thg-beauty.Customer_Segmentations.Bulk_Buyer_class where bb_flag = 1) bb
# ON cp.Customer_Key = bb.customer_key
# WHERE cp.Site_Key = {site_key}
# AND cp.order_date >= '{start_date_train}' AND cp.order_date <= '{end_date_train}'
# AND cp.Units > 0 
# AND cp.Order_Status = 'Despatched'
# AND cp.IS_GWP != 1
# AND cp.Is_Full_Size_GWP != 1
# and cp.Prestige_Region = '{prestige_region}'
# and cp.Country_Name = '{country_name}'
# --and cp.Customer_Key = 48444049
# AND bb.customer_key IS NULL
# GROUP BY cp.Customer_Key
# HAVING no_of_orders > 1; """
#     user_level_data_dataset = bq_loader.exec_bq_query(user_level_data)
#     return user_level_data_dataset
#change back to the original directory


#start_date_train,end_date_train,site_key,country_name,prestige_region