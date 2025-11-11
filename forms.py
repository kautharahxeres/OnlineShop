from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, HiddenField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo


class RegisterForm(FlaskForm):
	name = StringField('Full name', validators=[DataRequired(), Length(min=2, max=100)])
	email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
	password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
	confirm = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
	role = HiddenField('Role', default='user')
	submit = SubmitField('Register')
