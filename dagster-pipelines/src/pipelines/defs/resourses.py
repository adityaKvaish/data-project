import dagster as dg
import psycopg2
import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config
from pyspark.sql import SparkSession

class PostgresResource(dg.ConfigurableResource):
	host: str
	user: str
	password: str

	def connect(self, database: str):
		return psycopg2.connect(
			database,
			host=self.host,
			user=self.user,
			password=self.password,
			port=5432
		)

class AWSClientResource(dg.ConfigurableResource):
	aws_access_key_id: str
	aws_secret_access_key: str
	region_name: str
	endpoint_url: str

	def transfer_config(self) -> TransferConfig:
		return TransferConfig(
		multipart_chunksize=1073741824,
		multipart_threshold=1073741824,
		use_threads=False
	)

	def get_session(self) -> boto3.Session:
		return boto3.Session(
			aws_access_key_id=self.aws_access_key_id,
			aws_secret_access_key=self.aws_secret_access_key,
			region_name=self.region_name,
		)

	def client(self):
		return self.get_session().client(
			service_name='s3',
			endpoint_url=self.endpoint_url,
			config=Config(
        s3={"addressing_style": "path"},
        request_checksum_calculation="when_required",
        response_checksum_validation="when_required",
    	)
		)

class SparkConnectSession(dg.ConfigurableResource):
	sc_url: str
	
	def start(self):
		return SparkSession.builder.remote(self.sc_url).getOrCreate()

@dg.definitions
def resources():
	return dg.Definitions(
		resources={
			"postgres": PostgresResource(
				host = dg.EnvVar('POSTGRES_HOST'),
				user = dg.EnvVar('POSTGRES_USER'),
				password = dg.EnvVar('POSTGRES_PASS')
			),
			"bucket": AWSClientResource(
				aws_access_key_id=dg.EnvVar('S3_ACCESS_KEY'),
				aws_secret_access_key=dg.EnvVar('S3_SECRET_KEY'),
				region_name=dg.EnvVar('S3_REGION'),
				endpoint_url=dg.EnvVar('S3_ENDPOINT')
			),
			"spark": SparkConnectSession(sc_url=dg.EnvVar('SPARK_CONNECT'))
		}
	)