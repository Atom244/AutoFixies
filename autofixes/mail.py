import smtplib
from email.message import EmailMessage

from flask import current_app

from .models import JOB_STATUSES


def send_status_notification(job):
    """Отправляет клиенту письмо о новом статусе заявки."""
    if not current_app.config['MAIL_ENABLED']:
        return False

    client = getattr(job, 'client', None)
    if client is None or not client.email:
        return False

    status_name = JOB_STATUSES.get(job.status, job.status)
    message = EmailMessage()
    message['Subject'] = f'Статус заявки {job.job_code}: {status_name}'
    message['From'] = current_app.config['MAIL_FROM']
    message['To'] = client.email

    comment = job.worker_comment.strip() if job.worker_comment else ''
    text = (
        f'Здравствуйте, {client.username}!\n\n'
        f'Статус вашей заявки {job.job_code} изменён на «{status_name}».\n'
        f'Автомобиль: {job.model_name}\n'
        f'VIN: {job.vin}\n'
        f'Мастерская: {job.service_address}\n'
    )
    if comment:
        text += f'Комментарий работника: {comment}\n'

    message.set_content(text)

    server = None
    try:
        if current_app.config['MAIL_USE_SSL']:
            server = smtplib.SMTP_SSL(
                current_app.config['MAIL_SERVER'],
                current_app.config['MAIL_PORT'],
                timeout=15,
            )
        else:
            server = smtplib.SMTP(
                current_app.config['MAIL_SERVER'],
                current_app.config['MAIL_PORT'],
                timeout=15,
            )

        if current_app.config['MAIL_USE_TLS']:
            server.starttls()

        username = current_app.config['MAIL_USERNAME']
        password = current_app.config['MAIL_PASSWORD']
        if username:
            server.login(username, password)

        refused_recipients = server.send_message(message)
        if refused_recipients:
            current_app.logger.error(
                'SMTP-сервер отклонил адрес клиента для заявки %s: %s',
                job.job_code,
                ', '.join(refused_recipients),
            )
            return False
        return True
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        current_app.logger.error(
            'Не удалось отправить письмо о статусе заявки %s: %s',
            job.job_code,
            exc,
        )
        return False
    finally:
        if server is not None:
            try:
                server.quit()
            except (OSError, smtplib.SMTPException) as exc:
                current_app.logger.warning(
                    'Не удалось корректно закрыть SMTP-соединение: %s', exc
                )
                server.close()
