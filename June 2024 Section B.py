valid_input = False
while not valid_input:
    user_input = int(input("Enter an integer"))
    if user_input > 0:
        valid_input = True
    else:
        print("Invalid input. Please enter a positive integer.")
    
Increasing = 0
Decreasing = 0
    
list_of_digits = list(str(user_input))
count = 0
for i in range(count, len(list_of_digits)):
    for j in range(i+1, len(list_of_digits)):
        count += 1
        if list_of_digits[j] > list_of_digits[i]:
            Increasing += 1
        elif list_of_digits[j] < list_of_digits[i]:
            Decreasing += 1
        break

print("Increasing:", Increasing)
print("Decreasing:", Decreasing)

if Increasing != 0 and Decreasing != 0 and Increasing != Decreasing:
    print("The number is bouncy.")
elif Increasing == Decreasing:
    print("The number is perfectly bouncy")
elif Increasing == 0:
    print("The number is decreasing.")
elif Decreasing == 0:  
    print("The number is increasing.")
else:
    print("error")