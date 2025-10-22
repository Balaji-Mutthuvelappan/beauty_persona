#!/usr/bin/env python
# coding: utf-8

# In[20]:


import ast 
import pandas as pd
import numpy as np
# from one_pull_transcation import pull_customer_persona_data
from sklearn.preprocessing import LabelEncoder, StandardScaler
import pickle
import joblib
import os

import logging
from datetime import datetime

import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from datetime import date
from sklearn.cluster import KMeans

#Local modules
# from one_pull_transcation_prod import pull_customer_persona_data
from one_pull_transcation_prod_after_npd_issue import pull_customer_persona_data
from holidays import holiday_list
from cluster_profile_details import plot_pca_clusters
from df_to_bq import df_to_bq_customer_persona


# In[ ]:


# Create a unique log filename with timestamp
def setup_logging(log_dir=None):
    # If log_dir is provided, use it; otherwise, use current directory
    if log_dir is None:
        log_dir = os.getcwd()  # current working directory
    else:
        os.makedirs(log_dir, exist_ok=True)  # create folder if not exists

    log_filename = os.path.join(
        log_dir,
        f"persona_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )

    logging.basicConfig(
        filename=log_filename,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S"
    )
    console.setFormatter(formatter)
    logging.getLogger().addHandler(console)

    return logging


# In[2]:


# read the files


# In[19]:


def run_persona_segmentation(pickle_dictionary, df_persona, models_path):
    """
    Run clustering and persona tagging for each rule in pickle_dictionary.
    Writes outputs to BigQuery tables.
    """
    logging.info("=== Persona pipeline started ===")

    for index, row in pickle_dictionary.iterrows():
        site = row['Site']
        country_Group = row['Country_Group']
        order_type = int(row['Order_type'])
    
        logging.info(f"Processing: Site={site}, Country_Group={country_Group}, Order_Type={order_type}")
        
        #display(site, country_Group, order_type)
        
        min_positive_values_pkl_file_name = row['min_positive_values_pkl']
        q99_values_pkl_file_name = row['q99_values_pkl']
        kmean_model_pkl_file_name = row['kmean_model_pkl']
        scaler_model_pkl_file_name = row['scaler_model_pkl']
        # ---- Cluster Mapping ----
        cluster_mapping_str = row['Cluster_mapping']
        cluster_mapping = ast.literal_eval(cluster_mapping_str)
    
        # ---- filtering logic ----
        if site == 'Other' or country_Group == 'Other':
            # Take the combined model subset
            subset = df_persona[df_persona['Remarks'] == 'Combined_Model']
        else:
            subset = df_persona[
                (df_persona['Site'] == site) &
                (df_persona['Country_Group'] == country_Group)
            ]
        # ---- order type logic ----
        if order_type == 1:
            subset = subset[subset['no_of_orders'] == 1]
            #display(subset.shape, subset['Revenue'].sum())
            
        else:
            subset = subset[subset['no_of_orders'] != 1]
    
            #display(subset.shape, subset['Revenue'].sum())
        # ---- tagging logic ----
        subset['order_type'] = order_type
        subset_meta = subset[['Customer_Key', 'Site', 'Country_Group']].copy()
        # --- model load ---
        logging.info("Loading models and parameters...")
    
        # Build full paths safely
        min_positive_values_path = os.path.join(models_path, min_positive_values_pkl_file_name)
        q99_values_path = os.path.join(models_path, q99_values_pkl_file_name)
        kmean_model_path = os.path.join(models_path, kmean_model_pkl_file_name)
        scaler_model_path = os.path.join(models_path, scaler_model_pkl_file_name)
        
        # Load pickle and joblib files
        with open(min_positive_values_path, 'rb') as f:
            loaded_min_values = pickle.load(f)
        
        with open(q99_values_path, 'rb') as f:
            q99_values = pickle.load(f)
        
        kmeans_loaded = joblib.load(kmean_model_path)
        scaler_loaded = joblib.load(scaler_model_path)
    
        subset['Promo_Percentage'] = ((subset['list_revenue'] - subset['Product_Revenue']) / subset['list_revenue']) * 100
        min_positive_Discount_Percentage = loaded_min_values['min_positive_Discount_Percentage']
        min_positive_promo_Percentage = loaded_min_values['min_positive_Promo_Percentage']
        min_positive_gp_percentage = loaded_min_values['min_positive_gp_percentage']
        subset['Discount_Percentage_imputed'] = np.where(subset['Discount_Percentage'] < 0,min_positive_Discount_Percentage,subset['Discount_Percentage'])
        subset['Promo_Percentage_imputed'] = np.where(subset['Promo_Percentage'] < 0,min_positive_promo_Percentage,subset['Promo_Percentage'])
        subset['gp_rate_imputed'] = np.where(subset['gp_rate'] < 0,min_positive_gp_percentage,subset['gp_rate'])
        ## Capping the columns
        columns_to_be_capped = ['Revenue','AOV','AIV','Discount_Percentage','Discount_Percentage_imputed','Promo_Percentage','Promo_Percentage_imputed',
                                'Basket_Size','no_of_orders','no_of_products','Brands_Purchased','New_Launch_Products_Purchased','gp_rate_imputed','gp_rate',
                               ]
        #df_capped = df_persona_two_order.copy()
        for col in columns_to_be_capped :
            cap_value = q99_values[col]
            subset[f'{col}_capped'] = subset[col].clip(upper=cap_value)
        ## Applying log
        columns_to_be_scaled = ['Revenue_capped','AOV_capped', 'AIV_capped', 'Discount_Percentage_capped','Discount_Percentage_imputed_capped',
             'Promo_Percentage_capped','gp_rate_imputed_capped','gp_rate_capped','no_of_orders_capped', 'Promo_Percentage_imputed_capped','Pct_Products_FullPrice',
               'Basket_Size_capped','Brands_Purchased_capped','New_Launch_Products_Purchased_capped','no_of_products_capped','gp_rate','Revenue', 'AOV', 'AIV', 'Discount_Percentage','Basket_Size','no_of_orders',
                'no_of_products','Categories_Purchased', 'Brands_Purchased', 'New_Launch_Products_Purchased']
    # 'Body_Purchase_Orders_Pct','Skin_Purchase_Orders_Pct', 'Cosmetics_Purchase_Orders_Pct',
    # 'HairCare_Purchase_Orders_Pct', 'Fragrance_Purchase_Orders_Pct','Beauty_Box_Purchase_Orders_Pct', 'Others_Purchase_Orders_Pct',
        for col in columns_to_be_scaled:
            subset[col + '_log'] = np.log1p(subset[col])
        # In the future if the variables gets changed then we need to change it here
        columns_to_model_two_order =['Revenue_capped_log', 'no_of_products_capped_log', 'AIV_capped_log', 'Basket_Size_capped_log', 'no_of_orders_capped_log', 'Categories_Purchased_log', 'Brands_Purchased_capped_log', 
                           'New_Launch_Products_Purchased_capped_log']
        columns_to_model_one_order = ['Revenue_capped_log', 'no_of_products_capped_log', 'AIV_capped_log', 'Basket_Size_capped_log','Categories_Purchased_log', 'Brands_Purchased_capped_log', 
                           'New_Launch_Products_Purchased_capped_log']
        if order_type == 1:
            scaled_data  = scaler_loaded.transform(subset[columns_to_model_one_order])
            columns_with_actual_scale =  [col.replace("_log", "") for col in columns_to_model_one_order] + ['AOV_capped']
            subset['Cluster'] = kmeans_loaded.predict(scaled_data)
            logging.info(f"Cluster prediction complete. Unique clusters: {subset['Cluster'].nunique()}")
            cluster_profile = plot_pca_clusters(subset, columns_to_model_one_order, columns_with_actual_scale,cluster_col='Cluster', title="Customer Clusters (PCA projection)_pre",
                scale=True, scaler_type="standard")
            #display(subset.head(5))
            
        else:
            
            scaled_data  = scaler_loaded.transform(subset[columns_to_model_two_order])
            columns_with_actual_scale =  [col.replace("_log", "") for col in columns_to_model_two_order] + ['AOV_capped']
            subset['Cluster'] = kmeans_loaded.predict(scaled_data)
            logging.info(f"Cluster prediction complete. Unique clusters: {subset['Cluster'].nunique()}")
            cluster_profile = plot_pca_clusters(subset, columns_to_model_two_order, columns_with_actual_scale,cluster_col='Cluster', title="Customer Clusters (PCA projection)_pre",scale=True, scaler_type="standard")
            #display(subset.head(5))
        #For cluster name
        subset['Cluster_Name'] = subset['Cluster'].map(cluster_mapping)
        columns_to_bq= ['run_date','Business_Unit','Site','Country_Group','Customer_Key','Revenue', 'no_of_products', 'AIV', 'Basket_Size', 'no_of_orders', 
                        'Categories_Purchased', 'Brands_Purchased', 'New_Launch_Products_Purchased','AOV','Cluster','order_type','Cluster_Name']
        #subset[columns_to_bq]
        cluster_profile['site'] = site
        cluster_profile['country_Group'] = country_Group 
        cluster_profile['order_type'] = order_type
        cluster_profile['run_date'] = date.today()
        subset['run_date'] = date.today()
        #subset['order_type'] = order_type
        # Rename columns to match BQ schema
        cluster_profile = cluster_profile.rename(columns={"Count": "Customer_Count", "Contribution_%": "Customer_share_pct","Revenue_Share_%": "Revenue_Share_pct"})
        #We need to write data into two tables one will be for cluster profile other will be for cluster data. 
        table_name_for_customer = 'thg-beauty.Beauty_Data.Customer_Profile_Persona'
        table_name_for_cluster = 'thg-beauty.Beauty_Data.Cluster_Profile_Persona'
        df_to_bq_customer_persona(table_name_for_customer,subset[columns_to_bq])
        df_to_bq_customer_persona(table_name_for_cluster,cluster_profile)
        logging.info("Data successfully written to BigQuery")
##Need to change the dataframe names to subset


# In[ ]:

#C:\Users\balaji_muthuvelapp77\Deployment on VM\clustering\models

if __name__ == "__main__":
    log_dir = r"C:\Users\balaji_muthuvelapp77\Deployment on VM\clustering\log_files" 
    rule_config_path = r"C:\Users\balaji_muthuvelapp77\Deployment on VM\clustering\src"
    logger = setup_logging(log_dir)
    logging.info("Starting persona execution...")
    models_path = r'C:\Users\balaji_muthuvelapp77\Deployment on VM\Clustering\models'
    logging.info(f"data pull started")
    df_persona = pull_customer_persona_data()
    logging.info(f"data pull completed")
    logging.info(f"reading excel file")
    pickle_dictionary = pd.read_excel(fr'{rule_config_path }\pickele_file_dictionary.xlsx',sheet_name='rule_config')
    ##This line was added to handle the combined_models
    pickle_dictionary_model_mapping = pd.read_excel(fr'{rule_config_path }\pickele_file_dictionary.xlsx',sheet_name='model_mapping')
    pickle_dictionary_model_mapping  = pickle_dictionary_model_mapping.fillna('')
    # added this line as we have two different sites for dermstore, its not good to have two models. instagram and regular site
    df_persona['Site'] = np.where(df_persona['Site'] == 'Dermstore Instagram Checkout','Dermstore',df_persona['Site'])
    
    df_persona = pd.merge(df_persona,pickle_dictionary_model_mapping,how='left',on=['Business_Unit','Site','Country_Group'],indicator=True)
    #Main code for the entire pipeling
    run_persona_segmentation(pickle_dictionary, df_persona, models_path)
    logging.info(f"Run completed")

