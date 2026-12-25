
FROM node:22-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

FROM nginx:stable-alpine3.24

RUN apk upgrade --no-cache \
    && sed -i -E 's#^[[:space:]]*pid[[:space:]]+.*;#pid /tmp/nginx.pid;#' /etc/nginx/nginx.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

# Canary / Stable release identification
ARG RELEASE_CHANNEL=stable

RUN printf 'Release channel: %s\n' "$RELEASE_CHANNEL" \
    > /usr/share/nginx/html/release-info.txt

RUN addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app app \
    && chown -R 10001:10001 /usr/share/nginx/html /var/cache/nginx

USER 10001:10001

EXPOSE 8080

ENTRYPOINT []

CMD ["nginx", "-g", "daemon off;"]