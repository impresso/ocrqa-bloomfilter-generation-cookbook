#!/usr/bin/perl
use strict;
use warnings;
use utf8;
use open ':std', ':encoding(UTF-8)';  # Ensure all standard filehandles are UTF-8

while (my $line = <STDIN>) {
    chomp($line);
    my $word = (split(/\t/, $line))[1] // $line;  # Select the second part if tab exists, otherwise use the whole line
    # Skip words with less than 3 characters
    next if length($word) < 3;
    if ($word =~ /ß/) {  # Fix regex match for ß
        $word =~ s/ß/ss/i;
        print "$word\n";
        next;
    } 
    if ($word =~ /^ö/i) {
        $word =~ s/^ö/oe/i;
        print "$word\n";
    } elsif ($word =~ /^ü/i) {
        $word =~ s/^ü/ue/i;
        print "$word\n";
    } elsif ($word =~ /^ä/i) {
        $word =~ s/^ä/ae/i;
        print "$word\n";
    }
}
