#!/usr/bin/fish -N
# math if it starts with a digit and has an operator, else launch normally
if string match -qr '^[0-9.() ]*[0-9)][ 0-9.()xX×:+\-*/]*$' -- "$argv"; and string match -qr '[xX×:+\-*/]' -- "$argv"
    ~/.config/fuzzel/calc.fish $argv
else
    exec $argv
end
