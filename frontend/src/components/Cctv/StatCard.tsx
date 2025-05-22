import { Card, Text, Stack, HStack, Progress } from '@chakra-ui/react';
import { DivideIcon, Heading } from 'lucide-react';
import React from 'react';

interface StatCardProps {
  title: string;
  value: string;
  change: number;
  icon: typeof DivideIcon;
  color: string;
}

export const StatCard = ({ title, value, change, icon: Icon, color }: StatCardProps) => {
  return (
    <Card.Root bg={'gray.800'} borderRadius={'lg'} borderColor={'gray.600'} borderWidth={'1px'}>
        <Card.Body>
            <Stack>
                <HStack color="blue.500">
                <Icon />
                <Text fontWeight="medium">{title}</Text>
                </HStack>
                <Text fontSize="2xl" fontWeight="bold">
                {value}
                </Text>
                <Progress.Root 
                value={change}
                colorPalette={color}
                borderRadius="full"
                >
                <Progress.Track>
                    <Progress.Range />
                </Progress.Track>
                </Progress.Root>
            </Stack>
        </Card.Body>
    </Card.Root>
  );
};