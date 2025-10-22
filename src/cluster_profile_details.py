from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.decomposition import PCA
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt


def plot_pca_clusters(df, columns_to_scale, columns_to_cluster_profile, cluster_col='Cluster',
                      title="Customer Clusters (PCA projection)", scale=True, scaler_type="standard"):
    """
    Perform PCA on given columns, optionally scale them, plot clusters, and return cluster profile.

    Parameters:
    ----------
    df : pd.DataFrame
        The dataframe containing your data.
    columns_to_scale : list
        List of numeric columns used for PCA.
    columns_to_cluster_profile : list
        List of columns for which to calculate cluster-wise averages.
    cluster_col : str, optional
        Column name containing cluster labels (default: 'Cluster').
    title : str, optional
        Title for the plot.
    scale : bool, default True
        Whether to scale the columns before PCA.
    scaler_type : str, default 'standard'
        Type of scaler to use if scaling: 'standard' or 'minmax'.

    Returns:
    -------
    cluster_profile : pd.DataFrame
        Mean values of columns per cluster.
    """
    # Scale data if required
    if scale:
        if scaler_type == "standard":
            scaler = StandardScaler()
        elif scaler_type == "minmax":
            scaler = MinMaxScaler()
        else:
            raise ValueError("scaler_type must be 'standard' or 'minmax'")
        data_to_pca = scaler.fit_transform(df[columns_to_scale])
    else:
        data_to_pca = df[columns_to_scale].values

    # Reduce to 2 principal components
    pca = PCA(n_components=2)
    df_pca = pca.fit_transform(data_to_pca)

    # Add PCA results to dataframe
    df['PCA1'] = df_pca[:, 0]
    df['PCA2'] = df_pca[:, 1]

    # Plot PCA scatter
    plt.figure(figsize=(8, 6))
    sns.scatterplot(
        data=df,
        x='PCA1', y='PCA2',
        hue=cluster_col,
        palette='Set1',
        alpha=0.6
    )
    plt.title(title)
    plt.savefig('pca_plot.png')
    #plt.show()

    # Ensure Revenue is included in the aggregation columns
    if 'Revenue' not in columns_to_cluster_profile:
        columns_to_cluster_profile.append('Revenue')

    # Calculate and return cluster profile
    cluster_profile = df.groupby(cluster_col)[columns_to_cluster_profile].mean().round(2)

    # Add counts
    cluster_profile["Count"] = df[cluster_col].value_counts().sort_index()

# Add contribution %
    cluster_profile["Contribution_%"] = (cluster_profile["Count"] / cluster_profile["Count"].sum() * 100).round(2)

    # Total revenue per cluster
    cluster_profile["Total_Revenue"] = df.groupby(cluster_col)["Revenue"].sum().values
    
    # Revenue share % per cluster
    cluster_profile["Revenue_Share_%"] = (cluster_profile["Total_Revenue"] / cluster_profile["Total_Revenue"].sum() * 100).round(2)

# Reset index to make cluster_col a column
    cluster_profile = cluster_profile.reset_index()
    return cluster_profile
