 
# Clustering Model Project

This repository contains a clustering model built in Python for Customer-level segmentation. I have built separate model for LF CG UK, Derm CG US and Cult CG UK And one General model for other sites.
So there are 2 models for customers who transacted once and one for customers who made more than one transcations in last year.
In the Future if we need separate models for the thg sites then we need to create a separate model files.pkl but before that you need to change the model mapping sheet to be updated.

## Structure
- `notebooks/` → Model training notebooks for one order and second order & cluster_movement_analysis.ipynb for post model analysis.. We can use this notebook again for training the data.
- `src/` → Scripts to load and use the trained model.
- `models/` → Saved `.pkl` files.
- `data/` → Sample data.
- `requirements.txt` → Dependencies list.

## How to Run

1. Clone this repo:
   ```bash
   git clone https://github.com/Balaji-Mutthuvelappan/beauty_persona.git
   --cd clustering-model
