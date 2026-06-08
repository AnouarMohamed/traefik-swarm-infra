FROM alpine:3.7

RUN apk --no-cache add curl
RUN apk add --update docker openrc
RUN rc-update add docker boot

ENV CRON_SCHEDULE=${CRON_SCHEDULE}

ADD *.sh /
RUN chmod +x /*.sh
ENTRYPOINT ["./start.sh"]
