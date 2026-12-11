'''
Generate a random number
Ask the user to make a guess
if not a valid number
    print an error
if number < guess
    print too low
if number > guess
    print too high
else
    print well done 
'''

import random
number_to_guess = random.randint(1,100)

# loop 
while True:
    try:    
        guess = int(input("Guess the nuber between 1 and 100:    " ))



        if guess < number_to_guess:
            print('To low !')
        elif guess > number_to_guess :
            print("Too High !")
        else:
            print('Congrulations ! You guessed the number .',number_to_guess)
            print("Number was ",number_to_guess)
            break

    except ValueError:
        print("Please enter a valid number")
