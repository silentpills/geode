FROM node:26 AS build

# Add build argument for the API URL
ARG VITE_API_URL

# Set it as an environment variable
ENV VITE_API_URL=$VITE_API_URL

WORKDIR /app
COPY package*.json /app/
RUN npm ci

COPY . /app
RUN npm run build

FROM nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client

COPY --from=build /app/dist /usr/share/nginx/html/
COPY srv/nginx.conf /etc/nginx/nginx.conf
COPY srv/mime.types /etc/nginx/mime.types

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
