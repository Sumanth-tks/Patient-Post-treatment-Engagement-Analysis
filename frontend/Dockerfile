FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# next.config.ts is not supported — remove it, use next.config.js
RUN rm -f next.config.ts
EXPOSE 3000
CMD ["npm", "run", "dev"]
