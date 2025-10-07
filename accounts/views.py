# accounts/views.py
from django.contrib import messages, auth
from django.shortcuts import redirect, render
from accounts.models import Account
from .forms import RegistrationForm
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from carts.views import _cart_id 
from carts.models import Cart, Cartitem
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlparse

# Verification email
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMessage
import random

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            email = form.cleaned_data['email']
            phone_number = form.cleaned_data['phone_number']
            password = form.cleaned_data['password']

            # Generate username from email prefix, ensure uniqueness
            username = email.split('@')[0]
            if Account.objects.filter(username=username).exists():
                username = f"{username}{random.randint(1000, 9999)}"

            # Create user with hashed password
            user = Account.objects.create_user(  # type: ignore
                first_name=first_name,
                last_name=last_name,
                email=email,
                username=username,
                password=password,
            )
            user.phone_number = phone_number
            user.is_active = False  # Require email verification
            user.save()

            # Send activation email
            current_site = get_current_site(request)
            mail_subject = 'Please activate your account'
            message = render_to_string('accounts/account_verification_email.html', {
                'user': user,
                'domain': current_site,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
            })
            # Send email
            try:
                email_msg = EmailMessage(mail_subject, message, to=[email])
                email_msg.send(fail_silently=False)
                messages.success(request, 'We have sent you an activation email. Please check your inbox.')
            except Exception as e:
                messages.error(request, f"Error sending activation email: {e}")
                user.delete()  # Cleanup incomplete registration
                return redirect('register')

            # Redirect to login with verification message
            return redirect(f"{reverse('login')}?command=verification&email={email}")

        else:
            # Invalid form: redisplay with errors
            return render(request, 'accounts/register.html', {'form': form})

    # GET request: display registration form
    form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = auth.authenticate(email=email, password=password)
        
        if user is not None:
            try:
                # Ensure user is an Account instance
                account_user = Account.objects.get(email=user.email)

                # Try to get guest cart
                try:
                    cart = Cart.objects.get(cart_id=_cart_id(request))
                except Cart.DoesNotExist:
                    cart = None

                if cart:
                    is_cart_item_exists = Cartitem.objects.filter(cart=cart).exists()
                    if is_cart_item_exists:
                        cart_items = Cartitem.objects.filter(cart=cart)

                        # Get product variations by cart items
                        product_variation = []
                        for item in cart_items:
                            variation = item.variations.all()
                            product_variation.append(list(variation))

                        # Get cart items from user to access his product variations
                        user_cart_items = Cartitem.objects.filter(user=account_user)
                        ex_var_list = []
                        id_list = []
                        for item in user_cart_items:
                            existing_variation = item.variations.all()
                            ex_var_list.append(list(existing_variation))
                            id_list.append(item.pk)

                        # Compare guest and user variations and merge
                        for pr in product_variation:
                            if pr in ex_var_list:
                                index = ex_var_list.index(pr)
                                item_id = id_list[index]
                                item = Cartitem.objects.get(id=item_id)
                                item.quantity += 1
                                item.user = account_user
                                item.save()
                            else:
                                for item in cart_items:
                                    item.user = account_user
                                    item.save()

            except Account.DoesNotExist:
                messages.error(request, "Account not found.")
                return redirect('login')
            except Exception as e:
                print(f"Error merging cart: {e}")

            # Log the user in
            auth.login(request, user)
            messages.success(request, 'You are now logged in.')
            
            # Handle "next" redirection safely
            url = request.META.get('HTTP_REFERER')
            try:
                if url:
                    query = urlparse(url).query
                    params = dict(x.split('=') for x in query.split('&') if '=' in x)
                    if 'next' in params:
                        nextPage = params['next']
                        if url_has_allowed_host_and_scheme(nextPage, allowed_hosts=None):
                            return redirect(nextPage)
            except Exception:
                pass

            return redirect('dashboard')
        
        else:
            messages.error(request, 'Invalid email or password')
            return redirect('login')

    return render(request, 'accounts/login.html')


@login_required(login_url='login')
def logout(request):
    auth.logout(request)
    messages.success(request, 'You are logged out.')
    return redirect('login')


def activate(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Account.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        messages.success(request, 'Congratulations! Your account is activated.')
        return redirect('login')
    else:
        messages.error(request, 'Activation link is invalid!')
        return redirect('register')
 
   
@login_required(login_url='login')
def dashboard(request):
    return render(request, 'accounts/dashboard.html')


def forgotPassword(request):
    if request.method == 'POST':
        email = request.POST['email']
        user = Account.objects.filter(email__iexact=email).first()
        if user:
            # Send reset password email
            current_site = get_current_site(request)
            mail_subject = 'Reset Your Password'
            message = render_to_string('accounts/reset_password_email.html', {
                'user': user,
                'domain': current_site,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
            })
            # Send reset email
            try:
                email_msg = EmailMessage(mail_subject, message, to=[email])
                email_msg.send(fail_silently=False)
                messages.success(request, 'A password reset link has been sent to your email.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Error sending email: {e}')
                return redirect('forgotPassword')

        else:
            messages.error(request, 'No account found with that email address.')
            return redirect('forgotPassword')

    return render(request, 'accounts/forgotPassword.html')


def resetpassword_validate(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Account.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        request.session['uid'] = uid  # type: ignore
        messages.success(request, 'Please reset your password')
        return redirect('resetPassword')
    else:
        messages.error(request, 'This link has expired!')
        return redirect('login')
    
def resetPassword(request):
    if 'uid' not in request.session:
        messages.error(request, 'Session expired! Please try again.')
        return redirect('login')

    if request.method == 'POST':
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']

        if password == confirm_password:
            uid = request.session.get('uid')
            user = Account.objects.get(pk=uid)
            user.set_password(password)
            user.save()
            messages.success(request, 'Password reset successful. You can now log in with your new password.')
            request.session.pop('uid', None)
            return redirect('login')
        else:
            messages.error(request, 'Passwords do not match!')
            return redirect('resetPassword')

    return render(request, 'accounts/resetPassword.html')