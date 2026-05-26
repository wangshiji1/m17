from pyspark.sql import SparkSession
from pyspark import SparkConf
from config.settings import config

def create_spark_session():
    conf = SparkConf()
    conf.setMaster(config.SPARK_MASTER)
    conf.setAppName(config.SPARK_APP_NAME)
    conf.set("spark.sql.session.timeZone", "Asia/Shanghai")
    conf.set("spark.sql.shuffle.partitions", "200")
    conf.set("spark.executor.memory", "4g")
    conf.set("spark.driver.memory", "2g")
    
    spark = SparkSession.builder \
        .config(conf=conf) \
        .getOrCreate()
    
    return spark

def stop_spark_session(spark):
    if spark:
        spark.stop()