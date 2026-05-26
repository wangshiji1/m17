from pyspark.sql import DataFrame
from pyspark.sql.functions import col, when, to_timestamp, trim, upper, lit, udf
from pyspark.sql.types import DoubleType
from pyspark.ml.feature import Imputer
import re

class DataCleaner:
    def __init__(self, spark):
        self.spark = spark
    
    def remove_duplicates(self, df: DataFrame, subset=None) -> DataFrame:
        if subset:
            return df.dropDuplicates(subset)
        return df.dropDuplicates()
    
    def handle_missing_values(self, df: DataFrame) -> DataFrame:
        numeric_cols = [c for c, t in df.dtypes if t in ('double', 'int', 'float', 'bigint')]
        string_cols = [c for c, t in df.dtypes if t == 'string']
        
        if numeric_cols:
            imputer = Imputer(inputCols=numeric_cols, outputCols=numeric_cols)
            imputer.setStrategy("median")
            df = imputer.fit(df).transform(df)
        
        for col_name in string_cols:
            df = df.fillna({col_name: "UNKNOWN"})
        
        return df
    
    def standardize_formats(self, df: DataFrame) -> DataFrame:
        if "timestamp" in df.columns:
            df = df.withColumn("timestamp", to_timestamp(col("timestamp")))
        
        if "container_id" in df.columns:
            df = df.withColumn("container_id", upper(trim(col("container_id"))))
        
        if "terminal" in df.columns:
            df = df.withColumn("terminal", trim(col("terminal")))
        
        if "route" in df.columns:
            df = df.withColumn("route", upper(trim(col("route"))))
        
        return df
    
    def validate_coordinates(self, df: DataFrame) -> DataFrame:
        if "longitude" in df.columns and "latitude" in df.columns:
            df = df.filter(
                (col("longitude").between(-180, 180)) &
                (col("latitude").between(-90, 90))
            )
        return df
    
    def validate_container_id(self, df: DataFrame) -> DataFrame:
        if "container_id" in df.columns:
            container_pattern = r'^[A-Z]{4}[0-9]{7}$'
            
            def is_valid_container(container_id):
                if container_id is None:
                    return False
                return bool(re.match(container_pattern, container_id))
            
            validate_udf = udf(is_valid_container)
            df = df.filter(validate_udf(col("container_id")))
        return df
    
    def clean_data_pipeline(self, df: DataFrame) -> DataFrame:
        df = self.remove_duplicates(df, ["container_id", "timestamp"])
        df = self.standardize_formats(df)
        df = self.validate_coordinates(df)
        df = self.validate_container_id(df)
        df = self.handle_missing_values(df)
        return df
    
    def filter_by_terminal(self, df: DataFrame, terminal: str) -> DataFrame:
        return df.filter(col("terminal") == terminal)
    
    def filter_by_route(self, df: DataFrame, route: str) -> DataFrame:
        return df.filter(col("route") == route)
    
    def filter_by_time_range(self, df: DataFrame, start_time, end_time) -> DataFrame:
        return df.filter(
            (col("timestamp") >= start_time) &
            (col("timestamp") <= end_time)
        )