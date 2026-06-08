cd ./core

docker context use remote
docker build . -t ito/cleanup

cd ..

docker-compose down
docker-compose -f docker-compose.yaml up -d