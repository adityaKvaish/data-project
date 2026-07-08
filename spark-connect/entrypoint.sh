#!/bin/bash
set -e

AUTH_RESPONSE=$(curl -s -X POST "https://us.infisical.com/api/v1/auth/universal-auth/login" \
  -H "Content-Type: application/json" \
  -d '
{
  "clientId": "c56396d5-47f8-4880-98e6-ba3044beee5b",
  "clientSecret": "3048084c705adf483aa4b6d971996cbb3d08012926fa2fabeb06ed8a43a10294"
}
')

TOKEN=$(jq -r '.accessToken' <<< "$AUTH_RESPONSE")

SECRETS_RESPONSE=$(curl -s -G 'https://us.infisical.com/api/v4/secrets?secretPath=%2Fspark-connect-server&viewSecretValue=true&expandSecretReferences=false&includeImports=true&projectId=14165472-b47f-4527-b666-0bb7795200ef&environment=dev' \
 \
  -H "Authorization: Bearer ${TOKEN}")

SECRET_KEYS=$(jq -r '.secrets[].secretKey' <<< "$SECRETS_RESPONSE")
# echo "$SECRET_KEYS"

if [ -n "$SECRET_KEYS" ]; then
  eval "$(jq -r '.secrets[] | "export \(.secretKey|@sh)=\(.secretValue|@sh)"' <<< "$SECRETS_RESPONSE")"
else
  echo "WARNING: No secrets found."
fi

cat << EOF > policy.json
{
  "on_tcp_connect": [
    {
      "actions": [
        {
          "type": "restrict-ips",
          "config": {
            "enforce": true,
            "ip_policies": [
              "${NGROK_IP_POLICY}"
            ]
          }
        }
      ]
    }
  ]
}
EOF

hf-mount --no-disk-cache bucket "${BUCKET}" /mnt/data &
cloudflared service install "${TUNNEL_TOKEN}" &
ngrok tcp 15002 --traffic-policy-file policy.json --log=stdout &
sleep 10

exec /opt/spark/sbin/start-connect-server.sh \
  --conf spark.jars.ivy=/opt/spark/.ivy2 \
  --packages io.delta:delta-spark_2.13:4.3.0,io.delta:delta-storage:4.3.0 \
  --master "local[*]" \
  --conf "spark.sql.shuffle.partitions=10" \
  --conf "spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension" \
  --conf "spark.sql.catalog.spark_catalog=org.apache.spark.sql.delta.catalog.DeltaCatalog" \
  --conf "spark.sql.catalogImplementation=hive" \
  --conf "spark.sql.warehouse.dir=/mnt/data/lakehouse" \
  --conf "spark.hadoop.javax.jdo.option.ConnectionURL=jdbc:${POSTGRES_URI}" \
  --conf "spark.hadoop.javax.jdo.option.ConnectionUserName=${POSTGRES_USER}" \
  --conf "spark.hadoop.javax.jdo.option.ConnectionPassword=${POSTGRES_PASS}" \
  --conf "spark.hadoop.javax.jdo.option.ConnectionDriverName=org.postgresql.Driver" \
  --conf "spark.hadoop.datanucleus.autoCreateSchema=true" \
  --conf "spark.hadoop.datanucleus.autoCreateTables=true" \
  --conf "spark.hadoop.hive.metastore.schema.verification=false"