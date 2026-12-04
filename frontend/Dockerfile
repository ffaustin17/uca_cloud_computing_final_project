FROM node:24.15.0-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
FROM nginx:1.28.0-alpine
ARG RELEASE_VERSION=development
ARG SOURCE_REVISION=unknown
LABEL org.opencontainers.image.version=$RELEASE_VERSION org.opencontainers.image.revision=$SOURCE_REVISION
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
RUN printf '{"release":"%s","source_revision":"%s"}\n' "$RELEASE_VERSION" "$SOURCE_REVISION" > /usr/share/nginx/html/version.json
EXPOSE 80
