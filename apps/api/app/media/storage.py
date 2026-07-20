from functools import lru_cache
import boto3
from botocore.config import Config
from app.core.config import get_settings
class ObjectStorage:
    def __init__(self)->None:self.settings=get_settings()
    def _client(self,public:bool=False):
        endpoint=self.settings.s3_public_endpoint_url if public else self.settings.s3_endpoint_url
        return boto3.client("s3",endpoint_url=endpoint,region_name=self.settings.s3_region,aws_access_key_id=self.settings.aws_access_key_id,aws_secret_access_key=self.settings.aws_secret_access_key,config=Config(signature_version="s3v4"))
    def presign_post(self,key:str,content_type:str,max_bytes:int)->dict[str,object]:
        return self._client(public=True).generate_presigned_post(Bucket=self.settings.s3_bucket,Key=key,Fields={"Content-Type":content_type},Conditions=[{"Content-Type":content_type},["content-length-range",1,max_bytes]],ExpiresIn=600)
    def presign_get(self,key:str)->str:return self._client(public=True).generate_presigned_url("get_object",Params={"Bucket":self.settings.s3_bucket,"Key":key},ExpiresIn=3600)
    def download(self,key:str)->bytes:return self._client().get_object(Bucket=self.settings.s3_bucket,Key=key)["Body"].read()
    def upload(self,key:str,data:bytes,content_type:str)->None:self._client().put_object(Bucket=self.settings.s3_bucket,Key=key,Body=data,ContentType=content_type)
@lru_cache
def storage()->ObjectStorage:return ObjectStorage()
